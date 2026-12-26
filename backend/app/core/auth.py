from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models import User, UserRole, Workspace, Membership
from app.config import settings
from typing import Optional

security_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> User:
    if credentials:
        token = credentials.credentials
        payload = decode_access_token(token)
        if payload:
            user_id = payload.get("sub")
            if user_id:
                user = db.query(User).filter(User.id == user_id, User.status == "active").first()
                if user:
                    return user

    # Development fallback: If in development mode and no token or token is demo, default to active admin
    if settings.ENVIRONMENT == "development":
        user = db.query(User).filter(User.role == UserRole.ADMIN.value).first()
        if user:
            return user

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

def get_user_workspace(user: User, db: Session) -> Workspace:
    membership = (
        db.query(Membership)
        .filter(Membership.user_id == user.id, Membership.status == "active")
        .first()
    )
    if membership:
        ws = db.query(Workspace).filter(Workspace.id == membership.workspace_id).first()
        if ws:
            return ws

    ws = db.query(Workspace).first()
    if ws:
        return ws

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No active workspace found for this user"
    )

def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative privileges required"
        )
    return current_user
