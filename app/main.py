from fastapi import FastAPI

from app.config import settings
from app.routes import health, results

# A telemetria embutida do FastAPI vem ligada por padrão; o módulo de logs dela quebra com a
# versão atual do opentelemetry. Desligado até configurarmos o OTel de forma explícita.
app = FastAPI(title=settings.app_name, telemetry={"logs": False})
app.include_router(health.router)
app.include_router(results.router)
