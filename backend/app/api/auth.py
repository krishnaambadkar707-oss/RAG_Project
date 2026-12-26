from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_password, create_access_token
from app.core.auth import get_current_user
from app.models import User, Membership, Workspace
from app.schemas import LoginRequest, TokenResponse, UserOut, MeResponse

router = APIRouter(prefix="/api/v1", tags=["Authentication"])

@router.post("/auth/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        (User.username == req.username_or_email) | (User.email == req.username_or_email)
    ).first()

    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )

    access_token = create_access_token(data={"sub": user.id, "role": user.role})
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=UserOut.model_validate(user)
    )

@router.get("/me", response_model=MeResponse)
def get_current_identity(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Find user's active workspace membership
    membership = db.query(Membership).filter(Membership.user_id == current_user.id).first()
    if membership:
        workspace = db.query(Workspace).filter(Workspace.id == membership.workspace_id).first()
        workspace_id = workspace.id if workspace else "default"
        workspace_name = workspace.name if workspace else "Default Workspace"
        role = membership.role
    else:
        # Fallback to default
        workspace = db.query(Workspace).first()
        workspace_id = workspace.id if workspace else "default"
        workspace_name = workspace.name if workspace else "Atlas Core Workspace"
        role = current_user.role

    return MeResponse(
        user=UserOut.model_validate(current_user),
        workspace_id=workspace_id,
        workspace_name=workspace_name,
        role=role
    )
