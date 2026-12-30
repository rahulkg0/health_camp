import os
import sys
import traceback
from fastapi import FastAPI
from fastapi.responses import JSONResponse

API_DIR = os.path.dirname(os.path.abspath(__file__))
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

app = FastAPI()

try:
    from app.main import app as real_app  # noqa: E402

    app = real_app
except Exception as exc:  # pragma: no cover
    tb = traceback.format_exc()

    @app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def _startup_failure(full_path: str):
        return JSONResponse(
            status_code=500,
            content={"detail": f"Backend import failed: {exc}", "traceback": tb},
        )
