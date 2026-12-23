import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)

from app.config import settings


def build_provider() -> TracerProvider | None:
    """Monta o provider com os destinos configurados, ou None se não houver nenhum."""
    send_otlp = bool(os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"))
    if not send_otlp and not settings.traces_console:
        return None

    # O resource identifica quem gerou o trace: serviço, versão (SHA) e ambiente.
    resource = Resource.create(
        {
            "service.name": settings.app_name,
            "service.version": settings.version,
            "deployment.environment.name": settings.environment,
        }
    )
    provider = TracerProvider(resource=resource)
    if send_otlp:
        # Endpoint e token vêm de OTEL_EXPORTER_OTLP_ENDPOINT e OTEL_EXPORTER_OTLP_HEADERS.
        # O envio é em lotes e em segundo plano, para não atrasar as requisições.
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    if settings.traces_console:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    return provider


def configure_tracing() -> None:
    """Liga os traces. Sem um provider configurado, os spans do código não fazem nada."""
    provider = build_provider()
    if provider is not None:
        trace.set_tracer_provider(provider)
