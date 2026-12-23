from fastapi import FastAPI

from app.config import settings
from app.routes import health, results
from app.telemetry import configure_telemetry

configure_telemetry()

# O FastAPI já cria os spans e as métricas de cada requisição com os providers configurados acima.
# O módulo de logs dele quebrou com uma versão do opentelemetry, então segue desligado.
# O /health fica de fora: é chamado o tempo todo e distorceria traces e métricas.
app = FastAPI(
    title=settings.app_name,
    telemetry={"logs": False, "exclude": lambda scope: scope["path"] == "/health"},
)
app.include_router(health.router)
app.include_router(results.router)
