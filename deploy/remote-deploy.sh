#!/usr/bin/env bash
# Executa NA VPS depois que o código novo foi extraído em /opt/backend.
set -euo pipefail

cd /opt/backend

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi

.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet -r requirements.txt

sudo systemctl restart backend

# Espera o serviço subir e responder.
for i in $(seq 1 15); do
  if curl -fsS http://127.0.0.1:8000/health >/dev/null; then
    echo "backend saudável (tentativa $i)"
    exit 0
  fi
  sleep 2
done

echo "backend não respondeu ao /health" >&2
sudo journalctl -u backend -n 40 --no-pager >&2
exit 1
