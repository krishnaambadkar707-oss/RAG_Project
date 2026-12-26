from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, get_user_workspace
from app.models import User, EvaluationRun
from app.schemas import EvaluationRunOut, EvaluationRunCreate, EvaluationItemOut
from app.services.evaluation_service import get_evaluation_service

router = APIRouter(prefix="/api/v1/evaluations", tags=["Evaluation"])

def _serialize_run(r: EvaluationRun) -> EvaluationRunOut:
    items_out = [
        EvaluationItemOut(
            id=it.id,
            question=it.question,
            expected_sources=it.expected_sources,
            retrieved_sources=it.retrieved_sources,
            generated_answer=it.generated_answer,
            score=it.score,
            citation_checked=it.citation_checked,
            passed=it.passed,
            error_details=it.error_details
        )
        for it in r.items
    ]
    return EvaluationRunOut(
        id=r.id,
        name=r.name,
        dataset_size=r.dataset_size,
        hit_rate_at_k=r.hit_rate_at_k,
        recall_at_k=r.recall_at_k,
        citation_validity=r.citation_validity,
        groundedness_score=r.groundedness_score,
        avg_latency_ms=r.avg_latency_ms,
        error_rate=r.error_rate,
        status=r.status,
        created_at=r.created_at,
        items=items_out
    )

@router.get("/runs", response_model=List[EvaluationRunOut])
def list_evaluation_runs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    runs = db.query(EvaluationRun).order_by(EvaluationRun.created_at.desc()).all()
    return [_serialize_run(r) for r in runs]

@router.post("/run", response_model=EvaluationRunOut)
def trigger_evaluation(
    req: EvaluationRunCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    evaluator = get_evaluation_service()
    run = evaluator.run_evaluation(
        db=db,
        workspace_id=workspace.id,
        run_name=req.name or "Offline Benchmark"
    )
    return _serialize_run(run)

@router.delete("/runs/{id}")
def delete_evaluation_run(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    run = db.query(EvaluationRun).filter(EvaluationRun.id == id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    db.delete(run)
    db.commit()
    return {"status": "deleted", "run_id": id}
