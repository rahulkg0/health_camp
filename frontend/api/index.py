import os
import sys
import traceback

API_DIR = os.path.dirname(os.path.abspath(__file__))
if API_DIR not in sys.path:
    sys.path.insert(0, API_DIR)

try:
    from app.main import app  # noqa: E402, F401
except Exception as exc:  # pragma: no cover
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse

    tb = traceback.format_exc()
    app = FastAPI()

    @app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def _startup_failure(full_path: str):
        return JSONResponse(
            status_code=500,
            content={"detail": f"Backend import failed: {exc}", "traceback": tb},
        )
