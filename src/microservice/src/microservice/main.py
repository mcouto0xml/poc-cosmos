import os
import random
import logging
import httpx
import jwt
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import json



whoami = os.getenv("WHOAMI")
URL: str

match whoami:
    case "STABLE_1":
        URL = whoami
    case "STABLE_2":
        URL = whoami
    case "STABLE_3":
        URL = whoami
    case "FEAT_2":
        URL = whoami
    case "FEAT_3":
        URL = whoami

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
chosen_name = random.choice(NAMES)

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

# ---------------------------------------------------------------------------
# Route 1 - POST /action
# ---------------------------------------------------------------------------
@app.post("/action")
async def action(
    request: Request,
    background_tasks: BackgroundTasks,
    x_gnc: str = Header(default=None),
):
    payload: dict = {}
    
    # 1. Decode JWT (opcional)
    if x_gnc:
        try:
            payload: dict = jwt.decode(x_gnc, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            logger.warning("JWT expirado, continuando sem payload.")
        except jwt.InvalidTokenError as exc:
            logger.warning(f"JWT inválido: {exc}, continuando sem payload.")
    
    # 2. Validar variável de ambiente padrão
    default_url = os.getenv(URL)
    if not default_url:
        raise HTTPException(
            status_code=500, 
            detail=f"Variavel de ambiente {URL!r} nao definida."
        )
    
    # 3. Resolver URL destino
    next_url = payload.get(URL) if payload else None
    if not next_url:
        next_url = default_url
    
    # 4. Ler corpo e headers
    body = await request.body()
    original_headers = dict(request.headers)
    
    # 5. Parse body para extrair dados
    try:
        body_dict = json.loads(body) if body else {}
    except json.JSONDecodeError:
        body_dict = {}
    
    # 6. Extrair chosen_name e path do body
    now_name = body_dict.get("chosen_name", "unkown")
    
    # ✅ FIX: Verificar se path já existe no body (vem de instância anterior)
    if "path" in body_dict and isinstance(body_dict["path"], list):
        # Path já existe (esta instância é intermediária)
        path = body_dict["path"].copy()
        path.append(chosen_name)
    else:
        # Path não existe (esta é a primeira instância)
        path = [chosen_name]
    
    logger.info(f"Path atual: {path}")
    
    # 7. ⭐ Encaminhar requisição ANTES de retornar
    logger.info("Encaminhando requisição para %s (ANTES de retornar resposta).", next_url)
    
    try:
        # ✅ FIX: Modificar body para incluir path antes de encaminhar
        forwarded_body_dict = body_dict.copy()
        forwarded_body_dict["path"] = path  # Incluir path calculado
        forwarded_body_dict["chosen_name"] = chosen_name
        forwarded_body = json.dumps(forwarded_body_dict).encode()
        
        try:
            response = await forward_request(next_url, original_headers, forwarded_body)
        except:
            pass
        
        # ✅ Se receber path da resposta, usar esse path
        if isinstance(response, dict) and "path" in response:
            response_path = response.get("path", [])
            if isinstance(response_path, list):
                path = response_path
        
        logger.info(f"Path final após resposta: {path}")
            
    except Exception as exc:
        logger.error(f"Erro ao encaminhar requisição: {exc}")
        # Continuar com path calculado localmente
    
    # 8. Retornar 202 Accepted
    logger.info("Respondendo 202; encaminhamento já foi realizado.")
    return JSONResponse(
        status_code=202,
        content={
            "detail": "Requisicao recebida e encaminhada.",
            "target_url": next_url,
            "path": path,
            "chosen_name": chosen_name,
        }
    )
 
 
async def forward_request(url: str, headers: dict, body: bytes) -> dict:
    """
    Encaminha a requisição para a URL especificada.
    
    Args:
        url: URL destino
        headers: Headers originais (já contêm path se necessário)
        body: Body da requisição (já contém path modificado)
        
    Returns:
        dict: Resposta JSON da URL destino ou dicionário vazio
        
    Raises:
        Exception: Se houver erro na requisição
    """
    try:
        # Remover headers que não devem ser encaminhados
        filtered_headers = {
            k: v for k, v in headers.items()
            if k.lower() not in ['host', 'content-length']
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{url}/action",
                content=body,  # Body agora contém path modificado
                headers=filtered_headers,
            )
            
            logger.info(
                f"Requisição encaminhada com sucesso para {url}. Status: {response.status_code}"
            )
            
            # Parse JSON e retornar
            try:
                return response.json()
            except Exception:
                logger.warning(f"Resposta não é JSON válida: {response.text[:100]}")
                return {}
                
    except Exception as exc:
        logger.error(f"Erro ao encaminhar requisição para {url}: {exc}")
        raise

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


@app.get("/healthz")
async def health():
    url = os.getenv(URL)
    url = f"{url}/healthz"

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
    except Exception as exc:
        logger.warning("Dependency health check request failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Dependency health check failed",
        ) from exc

    if response.status_code == 200:
        return {"status": "ok"}

    raise HTTPException(
        status_code=response.status_code,
        detail="Dependency health check failed",
    )