# sentinela-backend

API FastAPI do projeto Sentinela (inteligência de mercado). Roda na VPS da Oracle Cloud
atrás do nginx, como serviço systemd `backend`.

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

- Pull request: `ruff` + `pytest` (`ci.yml`).
- Merge/push na `main`: CI + deploy por SSH na VPS (`deploy.yml`) + checagem pela porta 80.

Secrets do repositório: `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY` (chave privada de deploy)
e `VPS_KNOWN_HOSTS` (saída do `ssh-keyscan` da VPS).
