from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, get_user_workspace
from app.models import User, Feedback, Message
from app.schemas import FeedbackCreate, FeedbackOut

router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])

@router.post("", response_model=FeedbackOut)
def submit_feedback(
    req: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if req.rating not in ("helpful", "not_helpful"):
        raise HTTPException(status_code=400, detail="Rating must be 'helpful' or 'not_helpful'")

    workspace = get_user_workspace(current_user, db)
    msg = db.query(Message).filter(Message.id == req.message_id).first()
    if not msg or not msg.conversation or msg.conversation.workspace_id != workspace.id:
        raise HTTPException(status_code=404, detail="Message not found")

    existing = db.query(Feedback).filter(
        Feedback.message_id == req.message_id,
        Feedback.user_id == current_user.id
    ).first()

    if existing:
        existing.rating = req.rating
        existing.comment = req.comment or ""
        db.commit()
        db.refresh(existing)
        return existing

    feedback = Feedback(
        message_id=req.message_id,
        user_id=current_user.id,
        rating=req.rating,
        comment=req.comment or ""
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback
