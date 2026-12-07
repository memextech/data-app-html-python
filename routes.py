import hashlib
import os

from fastapi import FastAPI, APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates


def get_file_hash(filepath: str) -> str:
    with open(filepath, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def create_app(static_dir: str) -> FastAPI:
    api = APIRouter()
    templates = Jinja2Templates(directory=static_dir)

    @api.get("/health")
    def health():
        return {"ok": True}

    # Published apps run with WORKSHOP_APP_SLUG set. There the API schema and
    # docs pages stay off: they list every route to anyone who asks. Set
    # WORKSHOP_API_DOCS=1 to turn them back on for a published app.
    published = bool(os.environ.get("WORKSHOP_APP_SLUG"))
    show_docs = not published or os.environ.get("WORKSHOP_API_DOCS") == "1"
    app = FastAPI(
        docs_url="/docs" if show_docs else None,
        redoc_url="/redoc" if show_docs else None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.include_router(api, prefix="/api")

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        css_hash = get_file_hash(os.path.join(static_dir, "styles.css"))
        js_hash = get_file_hash(os.path.join(static_dir, "app.js"))
        return templates.TemplateResponse(
            request, "index.html", {"css_hash": css_hash, "js_hash": js_hash}
        )

    # Crawlers only look at the root path, but StaticFiles is mounted at
    # /static — without this route the file is unreachable at /robots.txt.
    @app.get("/robots.txt", include_in_schema=False)
    def robots():
        return FileResponse(os.path.join(static_dir, "robots.txt"))

    app.mount("/static", StaticFiles(directory=static_dir), name="ui")
    return app
