from typing import List
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import require_admin, get_user_workspace
from app.core.security import get_password_hash
from app.models import User, UserRole, AuditEvent, Membership
from app.schemas import UserOut, AuditEventOut

router = APIRouter(prefix="/api/v1/admin", tags=["Admin & Access Management"])

class UserCreateRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = "member"

class RoleUpdateRequest(BaseModel):
    role: str

@router.get("/users", response_model=List[UserOut])
def list_workspace_users(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ws = get_user_workspace(admin_user, db)
    member_ids = [
        m.user_id for m in db.query(Membership.user_id).filter(Membership.workspace_id == ws.id).all()
    ]
    users = (
        db.query(User)
        .filter(User.id.in_(member_ids))
        .order_by(User.created_at.desc())
        .all()
    ) if member_ids else []
    return [UserOut.model_validate(u) for u in users]

@router.post("/users", response_model=UserOut)
def create_workspace_user(
    req: UserCreateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    email_clean = req.email.strip().lower()
    if "@" not in email_clean or "." not in email_clean.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address")

    username_clean = req.username.strip()
    existing = db.query(User).filter(
        (User.username == username_clean) | (User.email == email_clean)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already exists")

    hashed_pw = get_password_hash(req.password)
    new_user = User(
        username=username_clean,
        email=email_clean,
        password_hash=hashed_pw,
        role=req.role if req.role in [UserRole.ADMIN.value, UserRole.MEMBER.value] else UserRole.MEMBER.value,
        status="active"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Add to admin's workspace
    ws = get_user_workspace(admin_user, db)
    membership = Membership(
        user_id=new_user.id,
        workspace_id=ws.id,
        role=new_user.role,
        status="active"
    )
    db.add(membership)

    audit = AuditEvent(
        actor_id=admin_user.id,
        action="user_created",
        resource_type="user",
        resource_id=new_user.id,
        metadata_json={"username": new_user.username, "role": new_user.role, "workspace_id": ws.id}
    )
    db.add(audit)
    db.commit()

    return UserOut.model_validate(new_user)

@router.patch("/users/{id}/role", response_model=UserOut)
def update_user_role(
    id: str,
    req: RoleUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ws = get_user_workspace(admin_user, db)
    membership = db.query(Membership).filter(
        Membership.user_id == id,
        Membership.workspace_id == ws.id
    ).first()
    user = db.query(User).filter(User.id == id).first()
    if not user or not membership:
        raise HTTPException(status_code=404, detail="User not found in workspace")

    if req.role not in [UserRole.ADMIN.value, UserRole.MEMBER.value]:
        raise HTTPException(status_code=400, detail="Invalid role specified")

    if user.role == UserRole.ADMIN.value and req.role != UserRole.ADMIN.value:
        admin_count = db.query(Membership).filter(
            Membership.workspace_id == ws.id,
            Membership.role == UserRole.ADMIN.value
        ).count()
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="Cannot demote the last workspace administrator")

    user.role = req.role
    membership.role = req.role

    audit = AuditEvent(
        actor_id=admin_user.id,
        action="role_updated",
        resource_type="user",
        resource_id=user.id,
        metadata_json={"new_role": req.role, "workspace_id": ws.id}
    )
    db.add(audit)
    db.commit()

    return UserOut.model_validate(user)

@router.get("/audit", response_model=List[AuditEventOut])
def list_audit_events(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    events = db.query(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(50).all()
    return [AuditEventOut.model_validate(e) for e in events]
