import pytest
from app.services.vector_store import LocalVectorStore, VectorRecord
from app.services.embeddings.mock_provider import MockEmbeddingProvider

def test_scope_isolation_blocks_cross_workspace(tmp_path):
    embedder = MockEmbeddingProvider()
    store = LocalVectorStore(persistence_file=str(tmp_path / "test_vector_index.json"))

    v1 = embedder.embed_text("Confidential financial forecast for workspace alpha")
    v2 = embedder.embed_text("Public documentation for workspace beta")

    store.add_records([
        VectorRecord(
            id="chunk-1",
            vector=v1,
            document_id="doc-1",
            workspace_id="ws-alpha",
            chunk_index=0,
            text="Confidential financial forecast for workspace alpha"
        ),
        VectorRecord(
            id="chunk-2",
            vector=v2,
            document_id="doc-2",
            workspace_id="ws-beta",
            chunk_index=0,
            text="Public documentation for workspace beta"
        )
    ])

    # Search within ws-beta should NEVER return chunk-1 from ws-alpha
    q_vec = embedder.embed_text("financial forecast")
    results = store.search(
        query_vector=q_vec,
        workspace_id="ws-beta",
        top_k=5,
        similarity_threshold=0.01
    )

    result_ids = [r.chunk_id for r in results]
    assert "chunk-1" not in result_ids
    assert all(r.workspace_id == "ws-beta" for r in results)

def test_collection_filtering(tmp_path):
    embedder = MockEmbeddingProvider()
    store = LocalVectorStore(persistence_file=str(tmp_path / "test_vector_index.json"))

    v1 = embedder.embed_text("HR policy document")
    v2 = embedder.embed_text("Engineering architecture document")
    v3 = embedder.embed_text("Uncategorized document")

    store.add_records([
        VectorRecord(
            id="chunk-hr",
            vector=v1,
            document_id="doc-hr",
            workspace_id="ws-1",
            collection_id="col-hr",
            chunk_index=0,
            text="HR policy document"
        ),
        VectorRecord(
            id="chunk-eng",
            vector=v2,
            document_id="doc-eng",
            workspace_id="ws-1",
            collection_id="col-eng",
            chunk_index=0,
            text="Engineering architecture document"
        ),
        VectorRecord(
            id="chunk-none",
            vector=v3,
            document_id="doc-none",
            workspace_id="ws-1",
            collection_id=None,
            chunk_index=0,
            text="Uncategorized document"
        )
    ])

    q_vec = embedder.embed_text("policy document")
    results = store.search(
        query_vector=q_vec,
        workspace_id="ws-1",
        collection_ids=["col-hr"],
        top_k=5,
        similarity_threshold=0.01
    )

    result_ids = [r.chunk_id for r in results]
    assert "chunk-hr" in result_ids
    assert "chunk-eng" not in result_ids
    assert "chunk-none" not in result_ids
    assert store.count(workspace_id="ws-1", collection_ids=["col-hr"]) == 1

    # Clearing a collection updates vector records cleanly
    store.clear_collection("col-hr", workspace_id="ws-1")
    assert store.count(workspace_id="ws-1", collection_ids=["col-hr"]) == 0
