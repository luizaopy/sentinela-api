# sentinela-api

[![deploy](https://github.com/luizaopy/sentinela-api/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/luizaopy/sentinela-api/actions/workflows/deploy.yml)

API do Sentinela, projeto de inteligência de mercado em desenvolvimento. Feita em FastAPI, roda em Docker em uma VPS da Oracle Cloud, atrás do nginx, e consulta resultados processados na AWS.

A infraestrutura da AWS, o painel e os alertas ficam no [infra-aws](https://github.com/luizaopy/infra-aws).

## Destaques

- **Deploy com rollback:** a versão nova sobe ao lado da atual e só recebe tráfego depois de responder.
- **Observabilidade:** traces e métricas com OpenTelemetry, enviados por OTLP ao Grafana Cloud.
- **Rastreabilidade:** o `/version` informa o commit que está no ar.
- **Container sem root:** o CI falha se a imagem rodar como root.
- **Aprendizado com falhas:** [postmortem de um teste de queda](docs/postmortems/2026-12-23-teste-de-queda-da-api.md).

## Do commit ao ar

```mermaid
flowchart TD
    PR[Pull request] --> CI[ruff, pytest e teste da imagem]
    CI --> MAIN[Merge na main]
    MAIN --> GHCR[Imagem no GHCR]
    GHCR --> NOVA[Versão nova sobe ao lado da atual]
    NOVA --> SAUDE{Health e versão corretos?}
    SAUDE -->|sim| TROCA[nginx aponta para a nova]
    SAUDE -->|não| MANTEM[A atual continua no ar]
```

As versões alternam entre as portas 8001 e 8002. A anterior fica parada, pronta para um rollback:

```bash
bash ~/sentinela-deploy.sh rollback
```

Se o CI ou o deploy falhar, um aviso chega no Discord.

## Endpoints

| Rota | Descrição |
| :-- | :-- |
| `GET /health` | Verificação de saúde |
| `GET /version` | Aplicação, ambiente e commit em execução |
| `GET /api/v1/results/{source}` | Últimos resultados de uma fonte, do mais novo para o mais antigo |
| `GET /docs` | Documentação interativa |

## Rodar localmente

Requer Python 3.12. A rota de resultados também precisa de credenciais da AWS com leitura no DynamoDB.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Testes e lint:

```powershell
pytest
ruff check .
```

Com Docker:

```bash
docker build -t sentinela-api .
docker run --rm -p 8000:8000 sentinela-api
```

## Estrutura

```text
app/               API, configuração, acesso ao DynamoDB e telemetria
deploy/            script de deploy e rollback executado na VPS
docs/postmortems/  análises de incidentes e testes de falha
tests/             testes automatizados
```

## Preparar a VPS (uma vez)

Precisa de `docker.io`, dos arquivos `/etc/sentinela/aws.env` e `/etc/sentinela/otel.env`, e do nginx com
`proxy_pass http://sentinela_api;`. A porta em uso fica em `/etc/nginx/conf.d/sentinela-upstream.conf`:

```nginx
upstream sentinela_api { server 127.0.0.1:8000; }
```

Secrets do repositório:

| Secret | Uso |
| :-- | :-- |
| `VPS_HOST` | Endereço da VPS |
| `VPS_USER` | Usuário do SSH |
| `VPS_SSH_KEY` | Chave privada de deploy |
| `VPS_KNOWN_HOSTS` | Saída do `ssh-keyscan` da VPS |
| `DISCORD_WEBHOOK_URL` | Aviso de falha no deploy |
