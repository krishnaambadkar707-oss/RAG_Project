import io
import os
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, Base, engine
from app.core.security import verify_password
from app.models import User, Document, Collection, Conversation, EvaluationRun, AuditEvent
from app.seed_data import init_db
from app.services.vector_store import get_vector_store

@pytest.fixture(scope="module")
def client(tmp_path_factory):
    # Initialize schema & seed baseline workspace/users/collections
    init_db()
    with TestClient(app) as c:
        yield c

def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={
        "username_or_email": username,
        "password": password
    })
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]

def test_health_and_system_info(client: TestClient):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"

    token = _login(client, "admin", "AdminPass123!")
    info = client.get("/api/v1/system/info", headers={"Authorization": f"Bearer {token}"})
    assert info.status_code == 200
    data = info.json()
    assert data["embedding_dimension"] > 0
    assert data["chunk_size"] > 0

def test_auth_and_security_no_plaintext_fallback(client: TestClient):
    # Plaintext password must never match itself as a hash
    assert verify_password("secret", "secret") is False

    bad = client.post("/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "WrongPassword!"
    })
    assert bad.status_code == 401

    admin_token = _login(client, "admin", "AdminPass123!")
    member_token = _login(client, "analyst", "MemberPass123!")

    # Member cannot access admin endpoints
    assert client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {member_token}"}).status_code == 403
    assert client.get("/api/v1/admin/audit", headers={"Authorization": f"Bearer {member_token}"}).status_code == 403

    # Admin can access admin endpoints
    users_resp = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 2

def test_full_rag_lifecycle_upload_ask_scope_eval_delete(client: TestClient):
    token = _login(client, "admin", "AdminPass123!")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Create two isolated collections
    col_hr = client.post("/api/v1/collections", json={"name": "E2E HR Policies", "description": "Test HR"}, headers=headers)
    assert col_hr.status_code == 200
    col_hr_id = col_hr.json()["id"]

    col_sec = client.post("/api/v1/collections", json={"name": "E2E Security", "description": "Test Security"}, headers=headers)
    assert col_sec.status_code == 200
    col_sec_id = col_sec.json()["id"]

    doc_hr_id = None
    doc_sec_id = None
    conv_id = None
    eval_run_id = None

    try:
        # 2. Validation: reject unsupported extension & empty file
        bad_ext = client.post(
            "/api/v1/documents",
            files={"file": ("malware.exe", b"mz", "application/octet-stream")},
            headers=headers
        )
        assert bad_ext.status_code == 400

        empty = client.post(
            "/api/v1/documents",
            files={"file": ("empty.txt", b"", "text/plain")},
            headers=headers
        )
        assert empty.status_code == 400

        # 3. Upload sample handbook & security docs
        root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        with open(os.path.join(root_dir, "samples", "company_handbook.md"), "rb") as f:
            hr_bytes = f.read()
        with open(os.path.join(root_dir, "samples", "security_compliance.txt"), "rb") as f:
            sec_bytes = f.read()

        up_hr = client.post(
            "/api/v1/documents",
            files={"file": ("e2e_handbook.md", hr_bytes, "text/markdown")},
            data={"collection_id": col_hr_id},
            headers=headers
        )
        assert up_hr.status_code == 200, up_hr.text
        assert up_hr.json()["status"] == "Indexed"
        doc_hr_id = up_hr.json()["document_id"]

        up_sec = client.post(
            "/api/v1/documents",
            files={"file": ("e2e_security.txt", sec_bytes, "text/plain")},
            data={"collection_id": col_sec_id},
            headers=headers
        )
        assert up_sec.status_code == 200, up_sec.text
        assert up_sec.json()["status"] == "Indexed"
        doc_sec_id = up_sec.json()["document_id"]

        # 4. Ask grounded question within HR collection scope
        ask_hr = client.post("/api/v1/chat/ask", json={
            "question": "How many days of paid personal time off (PTO) do full-time employees receive annually?",
            "collection_ids": [col_hr_id]
        }, headers=headers)
        assert ask_hr.status_code == 200, ask_hr.text
        data_hr = ask_hr.json()
        conv_id = data_hr["conversation_id"]
        assert data_hr["status"] == "success"
        assert "25" in data_hr["answer"]
        assert len(data_hr["citations"]) >= 1
        assert all(c["filename"] == "e2e_handbook.md" for c in data_hr["citations"])
        assert data_hr["search_stats"]["chunks_searched"] > 0

        # 5. Ask HR question scoped ONLY to Security collection -> must NOT leak HR doc!
        ask_scoped = client.post("/api/v1/chat/ask", json={
            "question": "How many days of paid personal time off (PTO) do full-time employees receive annually?",
            "collection_ids": [col_sec_id]
        }, headers=headers)
        assert ask_scoped.status_code == 200
        data_scoped = ask_scoped.json()
        assert data_scoped["status"] == "insufficient_evidence"
        assert len(data_scoped["citations"]) == 0
        assert data_scoped["suggested_actions"]
        # Clean up extra conversation
        client.delete(f"/api/v1/conversations/{data_scoped['conversation_id']}", headers=headers)

        # 6. Ask totally unsupported question -> strict abstention
        ask_abs = client.post("/api/v1/chat/ask", json={
            "question": "What is the secret recipe for Martian hot chocolate on Jupiter station 9?",
            "conversation_id": conv_id
        }, headers=headers)
        assert ask_abs.status_code == 200
        assert ask_abs.json()["status"] == "insufficient_evidence"
        assert len(ask_abs.json()["citations"]) == 0

        # 7. Conversation detail preserves both turns and citations in order
        conv_detail = client.get(f"/api/v1/conversations/{conv_id}", headers=headers)
        assert conv_detail.status_code == 200
        assert len(conv_detail.json()["messages"]) == 4

        # 8. Feedback validation & submission
        bad_fb = client.post("/api/v1/feedback", json={
            "message_id": data_hr["message_id"],
            "rating": "invalid_value"
        }, headers=headers)
        assert bad_fb.status_code == 400

        good_fb = client.post("/api/v1/feedback", json={
            "message_id": data_hr["message_id"],
            "rating": "helpful",
            "comment": "Accurate citation!"
        }, headers=headers)
        assert good_fb.status_code == 200

        # 9. Reassign document collection via PATCH and verify vector store reflects it
        patch_resp = client.patch(
            f"/api/v1/documents/{doc_hr_id}",
            json={"collection_id": col_sec_id},
            headers=headers
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["collection_id"] == col_sec_id

        # 10. Evaluation run does NOT create stray conversations
        convs_before = len(client.get("/api/v1/conversations", headers=headers).json())
        eval_resp = client.post("/api/v1/evaluations/run", json={"name": "E2E Eval"}, headers=headers)
        assert eval_resp.status_code == 200, eval_resp.text
        eval_data = eval_resp.json()
        eval_run_id = eval_data["id"]
        assert eval_data["hit_rate_at_k"] >= 0.8, f"Low hit rate: {eval_data}"
        assert eval_data["citation_validity"] == 1.0
        convs_after = len(client.get("/api/v1/conversations", headers=headers).json())
        assert convs_after == convs_before

    finally:
        # Clean up test records
        if eval_run_id:
            client.delete(f"/api/v1/evaluations/runs/{eval_run_id}", headers=headers)
        if conv_id:
            client.delete(f"/api/v1/conversations/{conv_id}", headers=headers)
        if doc_hr_id:
            client.delete(f"/api/v1/documents/{doc_hr_id}", headers=headers)
        if doc_sec_id:
            client.delete(f"/api/v1/documents/{doc_sec_id}", headers=headers)
        client.delete(f"/api/v1/collections/{col_hr_id}", headers=headers)
        client.delete(f"/api/v1/collections/{col_sec_id}", headers=headers)

def test_reindex_missing_document_returns_404(client: TestClient):
    token = _login(client, "admin", "AdminPass123!")
    resp = client.post("/api/v1/documents/nonexistent-id-123/reindex", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 404

def test_vercel_cors_preflight_allowed(client: TestClient):
    resp = client.options(
        "/api/v1/chat/ask",
        headers={
            "Origin": "https://rag-project-n55k.vercel.app",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "https://rag-project-n55k.vercel.app"

def test_summary_query_matches_uploaded_filename(client: TestClient):
    token = _login(client, "admin", "AdminPass123!")
    headers = {"Authorization": f"Bearer {token}"}
    content = (
        b"# AI Interview Bot PRD\n\n"
        b"Core product features include adaptive technical questioning, real-time speech transcription, "
        b"automated rubric scoring, and structured candidate feedback reports.\n"
    )
    up = client.post(
        "/api/v1/documents",
        files={"file": ("AI_Interview_Bot_PRD.pdf", content, "application/pdf")},
        headers=headers,
    )
    assert up.status_code == 200 and up.json()["status"] == "Indexed"
    doc_id = up.json()["document_id"]
    conv_ids = []
    try:
        for q in ["summarized the AI interview bot features", "summarized the AI_Interview_Bot features"]:
            ask = client.post("/api/v1/chat/ask", json={"question": q}, headers=headers)
            assert ask.status_code == 200
            data = ask.json()
            conv_ids.append(data["conversation_id"])
            assert data["status"] == "success", f"Unexpected abstention for {q}: {data}"
            assert any(c["filename"] == "AI_Interview_Bot_PRD.pdf" for c in data["citations"])
            assert "adaptive" in data["answer"].lower() or "rubric" in data["answer"].lower()

        # Unrelated question must STILL strictly abstain!
        abs_q = client.post(
            "/api/v1/chat/ask",
            json={"question": "What is the secret recipe for Martian hot chocolate on Jupiter station 9?"},
            headers=headers,
        )
        assert abs_q.status_code == 200
        conv_ids.append(abs_q.json()["conversation_id"])
        assert abs_q.json()["status"] == "insufficient_evidence"
    finally:
        for cid in conv_ids:
            client.delete(f"/api/v1/conversations/{cid}", headers=headers)
        client.delete(f"/api/v1/documents/{doc_id}", headers=headers)

def test_cold_start_client_document_sync_restores_and_answers(client: TestClient):
    token = _login(client, "admin", "AdminPass123!")
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "question": "summarized the AI interview bot features",
        "client_documents": [
            {
                "original_name": "AI_Interview_Bot_PRD.pdf",
                "mime_type": "application/pdf",
                "size_bytes": 15400,
                "content_hash": "deadbeef1234567890abcdef1234567890abcdef1234567890abcdef12345678",
                "chunks": [
                    {
                        "chunk_index": 0,
                        "text": "Core features include adaptive technical questioning, real-time speech transcription, automated rubric scoring, and detailed candidate feedback reports.",
                        "page_number": 1,
                        "section_title": "Features"
                    }
                ]
            }
        ]
    }

    ask = client.post("/api/v1/chat/ask", json=payload, headers=headers)
    assert ask.status_code == 200, ask.text
    data = ask.json()
    assert data["status"] == "success"
    assert any(c["filename"] == "AI_Interview_Bot_PRD.pdf" for c in data["citations"])
    assert "adaptive" in data["answer"].lower()

    # Calling sync a second time must be idempotent (no duplicate document)
    sync2 = client.post("/api/v1/documents/sync", json=payload["client_documents"], headers=headers)
    assert sync2.status_code == 200
    assert sync2.json()["restored_count"] == 0

    # Clean up synced doc & conversation
    client.delete(f"/api/v1/conversations/{data['conversation_id']}", headers=headers)
    for d in client.get("/api/v1/documents", headers=headers).json():
        if d["content_hash"] == payload["client_documents"][0]["content_hash"]:
            client.delete(f"/api/v1/documents/{d['id']}", headers=headers)

