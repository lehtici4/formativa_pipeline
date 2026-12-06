import logging
import os
import secrets

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel
from pythonjsonlogger.json import JsonFormatter

# ---------- logging estruturado ----------
# cada linha sai como um JSON com timestamp, nível, endpoint, ip e mensagem
handler = logging.StreamHandler()
handler.setFormatter(
    JsonFormatter(
        "%(asctime)s %(levelname)s %(message)s",
        rename_fields={"asctime": "timestamp", "levelname": "nivel", "message": "mensagem"},
        json_ensure_ascii=False,
    )
)
logger = logging.getLogger("devsecops-api")
logger.setLevel(logging.INFO)
logger.addHandler(handler)
logger.propagate = False

# credenciais vêm do ambiente, nada fixo no código
USUARIO = os.getenv("APP_USER", "")
SENHA = os.getenv("APP_PASSWORD", "")

app = FastAPI()

# contadores globais
metrics = {"requests": 0, "errors": 0, "failed_logins": 0}


def log(nivel: int, request: Request, mensagem: str, **extra):
    ip = request.client.host if request.client else "-"
    logger.log(nivel, mensagem, extra={"endpoint": request.url.path, "ip": ip, **extra})


@app.middleware("http")
async def registra_acesso(request: Request, call_next):
    metrics["requests"] += 1
    try:
        response = await call_next(request)
    except Exception:
        metrics["errors"] += 1
        log(logging.ERROR, request, "erro interno", exc_info=True)
        return JSONResponse({"detail": "erro interno"}, status_code=500)

    if response.status_code >= 400:
        metrics["errors"] += 1
    nivel = logging.WARNING if response.status_code >= 400 else logging.INFO
    log(nivel, request, "acesso", metodo=request.method, status=response.status_code)
    return response


class Login(BaseModel):
    usuario: str
    senha: str


@app.get("/healthcheck", response_class=PlainTextResponse)
def healthcheck():
    return "OK"


@app.get("/metrics")
def get_metrics():
    return metrics


@app.post("/login")
def login(dados: Login, request: Request):
    # compare_digest pra não vazar nada pelo tempo de resposta
    ok = (
        bool(USUARIO and SENHA)
        and secrets.compare_digest(dados.usuario, USUARIO)
        and secrets.compare_digest(dados.senha, SENHA)
    )
    if not ok:
        metrics["failed_logins"] += 1
        log(logging.WARNING, request, "falha de autenticação", usuario=dados.usuario)
        return JSONResponse({"detail": "usuário ou senha inválidos"}, status_code=401)

    log(logging.INFO, request, "login com sucesso", usuario=dados.usuario)
    return {"detail": "login ok"}
