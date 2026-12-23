from fastapi import FastAPI

from app.config import settings
from app.routes import health, results
from app.telemetry import configure_tracing

configure_tracing()

# O FastAPI já cria os spans de cada requisição usando o provider configurado acima.
# O módulo de logs dele quebrou com uma versão do opentelemetry, então segue desligado.
# O /health fica de fora: é chamado o tempo todo e só encheria a tela de traces.
app = FastAPI(
    title=settings.app_name,
    telemetry={"logs": False, "exclude": lambda scope: scope["path"] == "/health"},
)
app.include_router(health.router)
app.include_router(results.router)
