from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user, get_user_workspace
from app.models import User, Collection, Document
from app.schemas import CollectionCreate, CollectionOut
from app.services.vector_store import get_vector_store

router = APIRouter(prefix="/api/v1/collections", tags=["Collections"])

@router.get("", response_model=List[CollectionOut])
def list_collections(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    collections = (
        db.query(Collection)
        .filter(Collection.workspace_id == workspace.id)
        .order_by(Collection.created_at.desc())
        .all()
    )
    results = []
    for c in collections:
        doc_count = db.query(Document).filter(
            Document.workspace_id == workspace.id,
            Document.collection_id == c.id
        ).count()
        results.append(CollectionOut(
            id=c.id,
            workspace_id=c.workspace_id,
            name=c.name,
            description=c.description,
            document_count=doc_count,
            created_at=c.created_at
        ))
    return results

@router.post("", response_model=CollectionOut)
def create_collection(
    req: CollectionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Collection name cannot be empty.")

    workspace = get_user_workspace(current_user, db)
    new_col = Collection(
        workspace_id=workspace.id,
        name=name,
        description=req.description.strip() if req.description else "",
        created_by=current_user.id
    )
    db.add(new_col)
    db.commit()
    db.refresh(new_col)

    return CollectionOut(
        id=new_col.id,
        workspace_id=new_col.workspace_id,
        name=new_col.name,
        description=new_col.description,
        document_count=0,
        created_at=new_col.created_at
    )

@router.delete("/{id}")
def delete_collection(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    col = db.query(Collection).filter(
        Collection.id == id,
        Collection.workspace_id == workspace.id
    ).first()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found")

    # Unlink documents in DB AND in the vector index so search scope stays accurate
    db.query(Document).filter(
        Document.workspace_id == workspace.id,
        Document.collection_id == id
    ).update({"collection_id": None})
    get_vector_store().clear_collection(id, workspace_id=workspace.id)
    db.delete(col)
    db.commit()
    return {"status": "deleted", "collection_id": id}
