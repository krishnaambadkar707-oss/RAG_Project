import uuid
import time
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status, HTTPException, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.config import settings
from app.core.database import get_db
from app.core.auth import get_current_user, get_user_workspace
from app.models import User, Document, DocumentStatus
from app.schemas import SystemInfoResponse
from app.seed_data import init_db
from app.api import auth, documents, collections, chat, feedback, evaluations, admin
from app.services.embeddings import get_embedding_provider
from app.services.llm import get_llm_provider
from app.services.vector_store import get_vector_store

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB schema and seed demo records on startup
    init_db()
    yield

app = FastAPI(
    title="Atlas Knowledge API",
    description="Enterprise RAG Knowledge Assistant grounded in verifiable document evidence",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
import os
safe_origins = [o for o in settings.CORS_ORIGINS if o != "*"]
for dev_port in ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"]:
    if dev_port not in safe_origins:
        safe_origins.append(dev_port)
for env_host in [os.getenv("VERCEL_URL"), os.getenv("VERCEL_PROJECT_PRODUCTION_URL")]:
    if env_host:
        origin = env_host if env_host.startswith("http") else f"https://{env_host}"
        if origin not in safe_origins:
            safe_origins.append(origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=safe_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request ID & Audit Timing Middleware
@app.middleware("http")
async def request_id_and_timing_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    start_time = time.time()

    response = await call_next(request)

    process_time = round((time.time() - start_time) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(process_time)
    return response

# Standard HTTP Exception Handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "message": str(exc.detail)},
        headers=exc.headers
    )

# Request Validation Error Handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "message": "Request validation error"}
    )

# Global Safe Exception Handler (FR-11: Sanitized error categories, no raw leaks)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = getattr(request.state, "request_id", "unknown")
    print(f"[UNHANDLED SERVER ERROR] Request ID: {req_id} - {exc}")
    traceback.print_exc()
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "message": str(exc) if settings.ENVIRONMENT == "development" else "An unexpected error occurred while processing the request.",
            "request_id": req_id,
            "category": "system_error"
        }
    )

# Include Routers
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(collections.router)
app.include_router(chat.router)
app.include_router(feedback.router)
app.include_router(evaluations.router)
app.include_router(admin.router)

@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": "Atlas Knowledge Enterprise RAG",
        "version": "1.0.0",
        "embedding_provider": settings.EMBEDDING_PROVIDER,
        "llm_provider": settings.LLM_PROVIDER
    }

@app.get("/api/v1/system/info", response_model=SystemInfoResponse, tags=["Health"])
def system_info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    workspace = get_user_workspace(current_user, db)
    embedder = get_embedding_provider()
    llm = get_llm_provider()
    vector_store = get_vector_store()

    total_docs = db.query(Document).filter(Document.workspace_id == workspace.id).count()
    indexed_docs = db.query(Document).filter(
        Document.workspace_id == workspace.id,
        Document.status == DocumentStatus.INDEXED.value
    ).count()
    total_chunks = vector_store.count(workspace_id=workspace.id)

    return SystemInfoResponse(
        service="Atlas Knowledge Enterprise RAG",
        version="1.0.0",
        environment=settings.ENVIRONMENT,
        embedding_provider=settings.EMBEDDING_PROVIDER.lower(),
        embedding_model=embedder.model_name,
        embedding_dimension=embedder.dimension,
        llm_provider=settings.LLM_PROVIDER.lower(),
        llm_model=llm.model_name,
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        top_k_retrieval=settings.TOP_K_RETRIEVAL,
        similarity_threshold=settings.SIMILARITY_THRESHOLD,
        total_documents=total_docs,
        indexed_documents=indexed_docs,
        total_chunks=total_chunks,
        ephemeral_storage=(os.getenv("VERCEL") == "1" and settings.DATABASE_URL.startswith("sqlite"))
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
