import os
import sys

project_root = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(project_root, "backend")

if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.chdir(backend_dir)

try:
    import uvicorn
    from app.main import app
    from app.config import settings
    print("==================================================")
    print(f"   Starting Atlas Knowledge Backend on {settings.PORT}")
    print(f"   API Docs: http://{settings.HOST}:{settings.PORT}/docs")
    print("==================================================")
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
except ImportError as e:
    print(f"\n[ERROR] Missing required Python dependency: {e}")
    print("\nPlease install backend dependencies by running:")
    print("  pip install -r backend/requirements.txt\n")
    sys.exit(1)
