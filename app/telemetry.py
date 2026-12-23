import os

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)

from app.config import settings


def _otlp_enabled() -> bool:
    # Endpoint e token vêm de OTEL_EXPORTER_OTLP_ENDPOINT e OTEL_EXPORTER_OTLP_HEADERS.
    return bool(os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"))


def _resource() -> Resource:
    # Identifica quem gerou o dado: serviço, versão (SHA) e ambiente.
    return Resource.create(
        {
            "service.name": settings.app_name,
            "service.version": settings.version,
            "deployment.environment.name": settings.environment,
        }
    )


def build_tracer_provider() -> TracerProvider | None:
    """Monta o provider com os destinos configurados, ou None se não houver nenhum."""
    if not _otlp_enabled() and not settings.traces_console:
        return None

    provider = TracerProvider(resource=_resource())
    if _otlp_enabled():
        # O envio é em lotes e em segundo plano, para não atrasar as requisições.
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    if settings.traces_console:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    return provider


def build_meter_provider() -> MeterProvider | None:
    """Monta o provider de métricas, ou None se não houver para onde enviar."""
    if not _otlp_enabled():
        return None

    # As métricas são somadas em memória e enviadas a cada 60 segundos (padrão do SDK).
    reader = PeriodicExportingMetricReader(OTLPMetricExporter())
    return MeterProvider(resource=_resource(), metric_readers=[reader])


def configure_telemetry() -> None:
    """Liga traces e métricas. Sem provider configurado, os do código não fazem nada."""
    tracer_provider = build_tracer_provider()
    if tracer_provider is not None:
        trace.set_tracer_provider(tracer_provider)

    meter_provider = build_meter_provider()
    if meter_provider is not None:
        metrics.set_meter_provider(meter_provider)
