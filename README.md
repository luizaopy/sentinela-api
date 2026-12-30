# sentinela-api

API FastAPI do projeto Sentinela (inteligência de mercado). Roda na VPS da Oracle Cloud
atrás do nginx, em um container Docker.

## Rodar localmente

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
pytest
ruff check .
```

Endpoints: `/health`, `/version`, `/docs`.

## CI/CD 

- Pull request: `ruff` + `pytest` + teste da imagem Docker (`ci.yml`).
- Merge/push na `main` (`deploy.yml`): CI, publicação da imagem no GHCR, deploy por SSH e checagem pela porta 80.

A versão nova sobe ao lado da atual, alternando entre as portas 8001 e 8002. O nginx só muda para ela
depois que o `/health` e o `/version` respondem. A anterior fica parada, pronta para um rollback:

```bash
bash ~/sentinela-deploy.sh rollback
```

### Preparar a VPS (uma vez)

Precisa de `docker.io`, dos arquivos `/etc/sentinela/aws.env` e `/etc/sentinela/otel.env`, e do nginx com
`proxy_pass http://sentinela_api;`. A porta em uso fica em `/etc/nginx/conf.d/sentinela-upstream.conf`:

```nginx
upstream sentinela_api { server 127.0.0.1:8000; }
```

Secrets do repositório: `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY` (chave privada de deploy)
e `VPS_KNOWN_HOSTS` (saída do `ssh-keyscan` da VPS).
