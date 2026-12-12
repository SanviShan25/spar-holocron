import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .paths import BACKEND

load_dotenv(BACKEND / ".env")

from . import problems  # noqa: E402  (needs env loaded first for the routers below)
from . import seed_cache  # noqa: E402
from .routes import router as engine_router  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("spar")

seed_cache.restore()  # warm LLM / Setter / Codeforces answers survive Render's disk wipe

app = FastAPI(title="SPAR", version="0.1.0")

# Local dev, plus deployed frontends: ALLOWED_ORIGINS="https://a.com,https://b.com" and any *.vercel.app
_extra_origins = [o.strip().rstrip("/") for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", *_extra_origins],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(engine_router)

from .auth import ensure_demo_account  # noqa: E402
from .auth import router as auth_router  # noqa: E402

app.include_router(auth_router)
ensure_demo_account()  # demo / spar-demo-2026, recreated on every start (the disk is wiped on deploy)

# Twin + forensics (B) and growth (C) routers are mounted if they exist. Keeps main.py from breaking
# whenever someone's branch hasn't been merged yet.
try:
    from .twin.router import router as twin_router

    app.include_router(twin_router)
except ImportError:
    pass

try:
    from .forensics.router import router as forensics_router

    app.include_router(forensics_router)
except ImportError:
    pass

try:
    from .growth.router import router as growth_router

    app.include_router(growth_router)
except ImportError:
    pass


@app.exception_handler(problems.ProblemNotFound)
async def _problem_not_found(_: Request, exc: problems.ProblemNotFound):
    return JSONResponse(status_code=404, content={"error": f"unknown problem '{exc}'"})


@app.exception_handler(HTTPException)
async def _http_error(_: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": str(exc.detail)})


@app.exception_handler(RequestValidationError)
async def _bad_request(_: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    where = ".".join(str(p) for p in first.get("loc", []) if p != "body")
    msg = first.get("msg", "invalid request")
    return JSONResponse(status_code=422, content={"error": f"{where}: {msg}" if where else msg})


@app.exception_handler(Exception)
async def _unexpected(_: Request, exc: Exception):
    # full trace goes to the server log, the client just gets a short message
    log.exception("unhandled error")
    return JSONResponse(status_code=500, content={"error": f"internal error: {type(exc).__name__}"})


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/problems")
def list_problems():
    return [p.summary() for p in problems.list_all()]


@app.get("/problems/{problem_id}")
def get_problem(problem_id: str):
    return problems.load(problem_id).full()
