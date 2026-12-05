"""Serve the bundled offline demo on loopback with disposable state."""
import os
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles

from app import create_app


def demo_app(dist: Path, database: Path, token: str):
    api = create_app(db_path=database, token=token)
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"], www_redirect=False)
    api.mount("/", StaticFiles(directory=dist, html=True), name="web")
    return api


def main():
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if not (dist / "index.html").is_file():
        raise SystemExit("Missing frontend/dist. Use the demo ZIP or build the frontend first.")
    token = secrets.token_urlsafe(24)
    os.environ["NEXUS_REPOSITORIES"] = "{}"
    os.environ["NEXUS_ENABLE_OFFLINE_DEMO"] = "1"
    print("Open http://127.0.0.1:8000 and paste this token in Local repositories:", flush=True)
    print(token, flush=True)
    with TemporaryDirectory(prefix="nexus-demo-") as folder:
        api = demo_app(dist, Path(folder) / "demo.sqlite3", token)
        uvicorn.run(api, host="127.0.0.1", port=8000, proxy_headers=False)


if __name__ == "__main__":
    main()
