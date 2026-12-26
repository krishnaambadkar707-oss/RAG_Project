import os
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, Base, engine
from app.models import User, UserRole, Workspace, Membership, Collection, Document
from app.core.security import get_password_hash
from app.services.storage_service import get_storage_service

def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Check if workspace exists
        workspace = db.query(Workspace).first()
        if not workspace:
            workspace = Workspace(name="Atlas Enterprise Workspace")
            db.add(workspace)
            db.commit()
            db.refresh(workspace)

        # Check admin user
        admin = db.query(User).filter(User.username == "admin").first()
        if not admin:
            admin = User(
                username="admin",
                email="admin@atlas.local",
                password_hash=get_password_hash("AdminPass123!"),
                role=UserRole.ADMIN.value,
                status="active"
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)

            db.add(Membership(
                user_id=admin.id,
                workspace_id=workspace.id,
                role=UserRole.ADMIN.value,
                status="active"
            ))
            db.commit()

        # Check member user
        member = db.query(User).filter(User.username == "analyst").first()
        if not member:
            member = User(
                username="analyst",
                email="analyst@atlas.local",
                password_hash=get_password_hash("MemberPass123!"),
                role=UserRole.MEMBER.value,
                status="active"
            )
            db.add(member)
            db.commit()
            db.refresh(member)

            db.add(Membership(
                user_id=member.id,
                workspace_id=workspace.id,
                role=UserRole.MEMBER.value,
                status="active"
            ))
            db.commit()

        # Check collections
        col_names = [
            ("Product Specifications", "Technical product requirements, architecture notes, and design guidelines."),
            ("Company Handbook & Policies", "Internal workflows, security standards, and operational guidelines."),
            ("Engineering Architecture", "System interfaces, API contracts, and evaluation benchmarks.")
        ]
        created_cols = {}
        for name, desc in col_names:
            c = db.query(Collection).filter(Collection.name == name).first()
            if not c:
                c = Collection(
                    workspace_id=workspace.id,
                    name=name,
                    description=desc,
                    created_by=admin.id
                )
                db.add(c)
                db.commit()
                db.refresh(c)
            created_cols[name] = c

        # Pre-seed demo documents if not already indexed
        try:
            doc_count = db.query(Document).count()
            if doc_count == 0:
                storage = get_storage_service()
                root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
                candidates = [
                    (os.path.join(root_dir, "samples", "company_handbook.md"), "Company Handbook & Policies", "text/markdown"),
                    (os.path.join(root_dir, "samples", "security_compliance.txt"), "Company Handbook & Policies", "text/plain"),
                    (os.path.join(root_dir, "Enterprise_RAG_Knowledge_Assistant_PRD.pdf"), "Product Specifications", "application/pdf"),
                    (os.path.join(root_dir, "Enterprise_RAG_Knowledge_Assistant_UI_UX_Design.pdf"), "Product Specifications", "application/pdf")
                ]

                for full_path, col_target, mtype in candidates:
                    fname = os.path.basename(full_path)
                    if os.path.exists(full_path):
                        try:
                            with open(full_path, "rb") as f:
                                data = f.read()
                            target_path, content_hash = storage.save_file(data, fname)
                            col = created_cols.get(col_target)
                            new_doc = Document(
                                workspace_id=workspace.id,
                                collection_id=col.id if col else None,
                                original_name=fname,
                                storage_key=target_path,
                                mime_type=mtype,
                                size_bytes=len(data),
                                content_hash=content_hash,
                                status="Queued",
                                created_by=admin.id
                            )
                            db.add(new_doc)
                            db.commit()
                            db.refresh(new_doc)

                            storage.ingest_document(db, new_doc.id)
                        except Exception as e:
                            print(f"[Seed Notice] Skipped seeding {fname}: {e}")
            else:
                # Auto-retry any previously failed documents caused by missing optional parser packages
                storage = get_storage_service()
                retry_docs = db.query(Document).filter(
                    Document.status == "Needs attention",
                    Document.error_message.ilike("%No module named%")
                ).all()
                for d in retry_docs:
                    if os.path.exists(d.storage_key):
                        storage.ingest_document(db, d.id)
        except Exception as seed_err:
            print(f"[Seed Notice] Initial document seeding deferred: {seed_err}")

    finally:
        db.close()

if __name__ == "__main__":
    init_db()
    print("Database initialization and seeding completed successfully.")
