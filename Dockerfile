FROM python:3.12-slim

# Sem arquivos .pyc e com o log saindo na hora, sem ficar preso em buffer.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Usuário sem root e sem senha: limita o estrago se alguém explorar uma falha na API.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin sentinela

# Dependências antes do código: se só o código mudar, esta camada vem do cache.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# SHA do commit, informado no build. Aparece no /version. Fica no fim porque muda a cada build.
ARG VERSION=dev
ENV SENTINELA_VERSION=$VERSION

USER 10001

EXPOSE 8000

# A imagem slim não tem curl, então a checagem usa o próprio Python.
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
