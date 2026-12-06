import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "USUARIO", "leticia")
    monkeypatch.setattr(main, "SENHA", "senha-de-teste")
    for k in main.metrics:
        main.metrics[k] = 0
    return TestClient(main.app)


def test_healthcheck(client):
    r = client.get("/healthcheck")
    assert r.status_code == 200
    assert r.text == "OK"


def test_login_ok(client):
    r = client.post("/login", json={"usuario": "leticia", "senha": "senha-de-teste"})
    assert r.status_code == 200
    assert main.metrics["failed_logins"] == 0


def test_login_errado_conta_nas_metricas(client):
    r = client.post("/login", json={"usuario": "leticia", "senha": "errada"})
    assert r.status_code == 401
    m = client.get("/metrics").json()
    assert m["failed_logins"] == 1
    assert m["errors"] == 1


def test_sem_credenciais_configuradas_nao_loga_ninguem(client, monkeypatch):
    monkeypatch.setattr(main, "USUARIO", "")
    monkeypatch.setattr(main, "SENHA", "")
    assert client.post("/login", json={"usuario": "", "senha": ""}).status_code == 401


def test_contador_de_requisicoes(client):
    client.get("/healthcheck")
    client.get("/healthcheck")
    # a própria chamada ao /metrics também conta
    assert client.get("/metrics").json()["requests"] == 3


def test_log_tem_os_campos_pedidos(client, caplog):
    caplog.set_level("INFO", logger="devsecops-api")
    main.logger.addHandler(caplog.handler)
    client.post("/login", json={"usuario": "leticia", "senha": "errada"})
    registro = next(r for r in caplog.records if r.getMessage() == "falha de autenticação")
    assert registro.levelname == "WARNING"
    assert registro.endpoint == "/login"
    assert registro.ip
