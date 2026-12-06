# Formativa: implementação de pipeline

Atividade de DevSecOps (PUCPR, abril de 2026): uma API pequena em FastAPI com logging estruturado, empacotada em Docker e publicada no Docker Hub por uma pipeline no GitHub Actions.

## A API

| Endpoint | O que faz |
|---|---|
| `GET /healthcheck` | responde `OK` com 200 |
| `POST /login` | recebe `{"usuario": ..., "senha": ...}` e confere com `APP_USER` / `APP_PASSWORD` do ambiente |
| `GET /metrics` | contadores globais de requisições, erros e logins que falharam |

Um middleware conta todas as requisições e registra cada acesso no log. Qualquer resposta 4xx/5xx soma em `errors`, e uma exceção não tratada vira 500 com o stack trace no log.

As credenciais não ficam no código. Se as variáveis não estiverem definidas, o login simplesmente não aceita ninguém.

## Logs

Cada evento sai como uma linha JSON, com os campos que a atividade pedia (timestamp, nível, endpoint, IP e mensagem):

```json
{"timestamp": "2026-12-06 18:20:57,033", "nivel": "WARNING", "mensagem": "falha de autenticação", "endpoint": "/login", "ip": "172.17.0.1", "usuario": "a"}
{"timestamp": "2026-12-06 18:20:57,034", "nivel": "WARNING", "mensagem": "acesso", "endpoint": "/login", "ip": "172.17.0.1", "metodo": "POST", "status": 401}
{"timestamp": "2026-12-06 18:20:57,040", "nivel": "INFO", "mensagem": "acesso", "endpoint": "/healthcheck", "ip": "172.17.0.1", "metodo": "GET", "status": 200}
```

Na primeira versão eu montava o log como texto (`TS=... LVL=... EP=...`). Funcionava, mas pra filtrar num SIEM ou com `jq` o JSON é bem mais fácil. Login com sucesso e login com falha geram eventos separados do log de acesso, porque são os que interessam numa investigação.

## Pipeline

`.github/workflows/pipeline.yml`, em três jobs que dependem um do outro:

1. **integração**: instala as dependências e roda os testes (`app/test_main.py`);
2. **build**: gera a imagem Docker e guarda como artefato;
3. **push**: faz login no Docker Hub e publica com duas tags, o hash do commit e `latest`.

Em pull request só rodam as duas primeiras etapas. A publicação fica restrita à `main`. O login usa os secrets `DOCKER_USERNAME` e `DOCKER_PASSWORD` do repositório.

## Rodando local

```bash
cd app
pip install -r requirements.txt
APP_USER=leticia APP_PASSWORD=troque-isso uvicorn main:app --reload
```

```bash
docker build -t api-fastapi ./app
docker run -p 8000:8000 -e APP_USER=leticia -e APP_PASSWORD=troque-isso api-fastapi
```
