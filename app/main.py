from fastapi import FastAPI, Request
import logging
import datetime

app = FastAPI()

# Configuração simples de logging estruturado
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("devsecops-api")

# Contadores globais 
metrics = {"requests": 0, "errors": 0, "failed_logins": 0}

@app.get("/healthcheck")
def healthcheck():
    metrics["requests"] += 1
    return {"status": "OK"} # 

@app.get("/metrics")
def get_metrics():
    return metrics # [cite: 20]

@app.post("/login")
async def login(request: Request):
    # Exemplo de lógica de log estruturado 
    client_ip = request.client.host
    timestamp = datetime.datetime.utcnow().isoformat()
    
    # Simulação de falha para o exercício
    metrics["failed_logins"] += 1
    logger.warning(f"TS={timestamp} LVL=WARNING EP=/login IP={client_ip} MSG=Failed login attempt")
    return {"message": "Login failed"}