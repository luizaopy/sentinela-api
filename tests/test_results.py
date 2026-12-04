import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient

from app.db import get_table
from app.main import app

client = TestClient(app)


class FakeTable:
    def __init__(self, items=None, error=None):
        self.items = items or []
        self.error = error
        self.last_query = None

    def query(self, **kwargs):
        if self.error:
            raise self.error
        self.last_query = kwargs
        return {"Items": self.items}


@pytest.fixture
def fake_table():
    table = FakeTable(
        items=[
            {
                "pk": "SOURCE#teste",
                "sk": "2026-12-02T20:48:40+00:00",
                "s3_key": "raw/2026/12/02/abc.json",
                "payload": '{"preco": 10}',
            }
        ]
    )
    app.dependency_overrides[get_table] = lambda: table
    yield table
    app.dependency_overrides.clear()


def test_lista_resultados_da_fonte(fake_table):
    response = client.get("/api/v1/results/teste?limit=5")
    assert response.status_code == 200
    assert response.json() == {
        "source": "teste",
        "count": 1,
        "items": [
            {
                "collected_at": "2026-12-02T20:48:40+00:00",
                "s3_key": "raw/2026/12/02/abc.json",
                "payload": {"preco": 10},
            }
        ],
    }
    assert fake_table.last_query["Limit"] == 5
    assert fake_table.last_query["ScanIndexForward"] is False


def test_fonte_invalida_retorna_422(fake_table):
    assert client.get("/api/v1/results/a%20b").status_code == 422


def test_limite_fora_do_intervalo_retorna_422(fake_table):
    assert client.get("/api/v1/results/teste?limit=0").status_code == 422
    assert client.get("/api/v1/results/teste?limit=101").status_code == 422


def test_erro_do_dynamodb_vira_502():
    error = ClientError({"Error": {"Code": "AccessDenied", "Message": "negado"}}, "Query")
    app.dependency_overrides[get_table] = lambda: FakeTable(error=error)
    try:
        response = client.get("/api/v1/results/teste")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 502
