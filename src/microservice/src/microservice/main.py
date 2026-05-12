import os
import random
import logging
import httpx
import jwt
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager

URL = "NEXT_URL_1"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Name pool - one is chosen randomly at startup
# ---------------------------------------------------------------------------
NAMES = [
    "Enrico", "Thiago", "Luis", "Rafael", "Sopinha",
    "Matheus", "Yanomã", "Sté", "Cícero", "Leo",
]

chosen_name: str = ""

# ---------------------------------------------------------------------------
# JWT settings
# JWT_SECRET and JWT_ALGORITHM must be set as environment variables.
# Defaults below are for local development only.
# ---------------------------------------------------------------------------
JWT_SECRET    = os.getenv("JWT_SECRET", "supersecret")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")


# ---------------------------------------------------------------------------
# App lifecycle - pick a random name once at startup
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    global chosen_name
    chosen_name = random.choice(NAMES)
    logger.info("Name chosen at startup: %s", chosen_name)
    yield


app = FastAPI(title="GNC API", lifespan=lifespan)

async def forward_request(target_url: str, headers: dict, body: bytes) -> None:
    """Background task: fires AFTER the response is already sent to the client."""
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            upstream = await client.post(target_url, content=body, headers=headers)
        logger.info("Background POST %s -> status %s", target_url, upstream.status_code)
    except httpx.RequestError as exc:
        logger.error("Background POST to %s failed: %s", target_url, exc)


# ---------------------------------------------------------------------------
# Route 1 - POST /action
# ---------------------------------------------------------------------------
@app.post("/action")
async def action(
    request: Request,
    background_tasks: BackgroundTasks,
    x_gnc: str = Header(...),
):
    # 1. Decode JWT
    try:
        payload: dict = jwt.decode(x_gnc, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        pass
    except jwt.InvalidTokenError as exc:
        pass
    
    default_url = os.getenv(URL)
    if not default_url:
        raise HTTPException(status_code=500, detail=f"Variavel de ambiente {default_url!r} nao definida.")
 
    # 2. Resolve env-var name from payload
    next_url = payload.get(URL)
    if not next_url:
        next_url = default_url
 
    # 4. Read body and schedule background POST (runs AFTER response is sent)
    body = await request.body()
    original_headers = dict(request.headers)
    background_tasks.add_task(forward_request, next_url, original_headers, body)
 
    # 5. Return immediately - 202 Accepted
    logger.info("Responding 202 immediately; background POST to %s scheduled.", next_url)
    return JSONResponse(
        status_code=202,
        content={
            "chosen_name": chosen_name,
            "detail": "Requisicao recebida. O encaminhamento sera feito em background.",
            "target_url": next_url,
        },
    )

# ---------------------------------------------------------------------------
# Route 2 - GET /crash
# ---------------------------------------------------------------------------
@app.get("/crash")
async def crash():
    """
    Intentionally kills the process with a non-zero exit code,
    simulating a fatal crash that brings the application down.
    """
    logger.critical("GET /crash hit - killing the process now!")
    os._exit(1)   # bypasses all Python cleanup; process dies immediately