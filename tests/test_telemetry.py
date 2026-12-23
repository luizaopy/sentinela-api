import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from app.config import settings
from app.db import get_table
from app.main import app
from app.routes import results
from app.telemetry import build_provider

client = TestClient(app)


class FakeTable:
    def __init__(self, error=None):
        self.error = error

    def query(self, **kwargs):
        if self.error:
            raise self.error
        return {"Items": []}


@pytest.fixture
def spans(monkeypatch):
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(results, "tracer", provider.get_tracer("teste"))
    yield exporter
    app.dependency_overrides.clear()


def test_consulta_gera_span_do_dynamodb(spans):
    app.dependency_overrides[get_table] = lambda: FakeTable()
    assert client.get("/api/v1/results/teste").status_code == 200

    (span,) = spans.get_finished_spans()
    assert span.attributes["db.system.name"] == "aws.dynamodb"
    assert span.attributes["db.response.returned_rows"] == 0
    assert span.status.status_code is StatusCode.UNSET


def test_falha_do_dynamodb_marca_span_com_erro(spans):
    error = ClientError({"Error": {"Code": "AccessDenied", "Message": "negado"}}, "Query")
    app.dependency_overrides[get_table] = lambda: FakeTable(error)
    assert client.get("/api/v1/results/teste").status_code == 502

    (span,) = spans.get_finished_spans()
    assert span.status.status_code is StatusCode.ERROR


def test_sem_destino_configurado_nao_liga_traces(monkeypatch):
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    monkeypatch.setattr(settings, "traces_console", False)
    assert build_provider() is None


def test_endpoint_otlp_liga_traces(monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
    provider = build_provider()
    try:
        assert provider.resource.attributes["service.name"] == settings.app_name
    finally:
        provider.shutdown()
