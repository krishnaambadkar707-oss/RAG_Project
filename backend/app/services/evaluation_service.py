import time
from typing import List
from sqlalchemy.orm import Session
from app.models import EvaluationRun, EvaluationItem, User
from app.services.rag_service import get_rag_service

# Predefined standard offline evaluation test set covering seeded enterprise documents + strict abstention
CURATED_TEST_QUESTIONS = [
    {
        "question": "How many days of paid personal time off (PTO) do full-time employees receive annually?",
        "expected_topics": ["25 days", "PTO", "annual"],
        "is_supported": True
    },
    {
        "question": "What are the remote work and in-office collaboration days in the employee handbook?",
        "expected_topics": ["hybrid", "three days", "Tuesdays", "Thursdays"],
        "is_supported": True
    },
    {
        "question": "What is the annual professional development and learning stipend?",
        "expected_topics": ["2,500", "stipend", "conferences"],
        "is_supported": True
    },
    {
        "question": "What encryption standards are used for data in transit and data at rest?",
        "expected_topics": ["TLS 1.3", "AES-256"],
        "is_supported": True
    },
    {
        "question": "What happens within 60 seconds when an administrator deletes a document?",
        "expected_topics": ["60 seconds", "removed", "purged", "vector"],
        "is_supported": True
    },
    {
        "question": "What is the secret recipe for Martian hot chocolate on Jupiter station 9?",
        "expected_topics": ["couldn't find enough evidence"],
        "is_supported": False
    }
]

class EvaluationService:
    def __init__(self):
        self.rag = get_rag_service()

    def run_evaluation(self, db: Session, workspace_id: str, run_name: str = "Benchmark Evaluation") -> EvaluationRun:
        eval_run = EvaluationRun(
            name=run_name,
            dataset_size=len(CURATED_TEST_QUESTIONS),
            status="running"
        )
        db.add(eval_run)
        db.commit()
        db.refresh(eval_run)

        total_latencies = []
        hits = 0
        valid_citations_count = 0
        topic_scores = []
        total_eval_items = len(CURATED_TEST_QUESTIONS)
        eval_items: List[EvaluationItem] = []

        active_user = db.query(User).filter(User.status == "active").first() or db.query(User).first()
        eval_user_id = active_user.id if active_user else "eval-system-actor"

        for item in CURATED_TEST_QUESTIONS:
            q = item["question"]
            t0 = time.time()
            try:
                # Run ephemerally so benchmarks never pollute real conversation history
                resp = self.rag.ask(
                    db=db,
                    question=q,
                    workspace_id=workspace_id,
                    user_id=eval_user_id,
                    persist_conversation=False
                )
                latency = int((time.time() - t0) * 1000)
                total_latencies.append(latency)

                # Citation validity: every displayed citation must resolve with filename & excerpt
                cit_valid = True
                if resp.citations:
                    cit_valid = all(bool(c.filename and c.excerpt and c.chunk_id) for c in resp.citations)
                if cit_valid:
                    valid_citations_count += 1

                answer_lower = resp.answer.lower()
                expected = item["expected_topics"]
                matched_topics = [t for t in expected if t.lower() in answer_lower]
                topic_ratio = len(matched_topics) / max(1, len(expected))

                if item["is_supported"]:
                    passed = resp.status == "success" and len(resp.citations) > 0 and topic_ratio >= 0.5
                    item_score = round((0.5 if (resp.status == "success" and len(resp.citations) > 0) else 0.0) + 0.5 * topic_ratio, 3)
                    err_detail = None if passed else f"Missing expected terms: {[t for t in expected if t not in matched_topics]}"
                else:
                    passed = resp.status == "insufficient_evidence" and len(resp.citations) == 0
                    item_score = 1.0 if passed else 0.0
                    err_detail = None if passed else "Expected strict abstention on unsupported question"

                topic_scores.append(item_score)
                if passed:
                    hits += 1

                retrieved_names = list(dict.fromkeys([c.filename for c in resp.citations])) if resp.citations else []

                eval_items.append(EvaluationItem(
                    run_id=eval_run.id,
                    question=q,
                    expected_sources=expected,
                    retrieved_sources=retrieved_names,
                    generated_answer=resp.answer,
                    score=item_score,
                    citation_checked=cit_valid,
                    passed=passed,
                    error_details=err_detail
                ))

            except Exception as e:
                topic_scores.append(0.0)
                eval_items.append(EvaluationItem(
                    run_id=eval_run.id,
                    question=q,
                    expected_sources=item["expected_topics"],
                    retrieved_sources=[],
                    generated_answer="Error during pipeline execution",
                    score=0.0,
                    citation_checked=False,
                    passed=False,
                    error_details=str(e)
                ))

        db.add_all(eval_items)

        hit_rate = round(hits / total_eval_items, 3)
        cit_rate = round(valid_citations_count / total_eval_items, 3)
        groundedness = round(sum(topic_scores) / total_eval_items, 3) if topic_scores else 0.0
        avg_lat = int(sum(total_latencies) / len(total_latencies)) if total_latencies else 0

        eval_run.hit_rate_at_k = hit_rate
        eval_run.recall_at_k = hit_rate
        eval_run.citation_validity = cit_rate
        eval_run.groundedness_score = groundedness
        eval_run.avg_latency_ms = avg_lat
        eval_run.error_rate = round(1.0 - hit_rate, 3)
        eval_run.status = "completed"
        db.commit()
        db.refresh(eval_run)

        return eval_run

_eval_service = None

def get_evaluation_service() -> EvaluationService:
    global _eval_service
    if _eval_service is None:
        _eval_service = EvaluationService()
    return _eval_service
