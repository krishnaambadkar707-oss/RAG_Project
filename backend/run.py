import os
import sys

backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.chdir(backend_dir)

import uvicorn
from app.main import app
from app.config import settings

if __name__ == "__main__":
    print("==================================================")
    print(f"   Starting Atlas Knowledge Backend on {settings.PORT}")
    print(f"   API Docs: http://{settings.HOST}:{settings.PORT}/docs")
    print("==================================================")
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
