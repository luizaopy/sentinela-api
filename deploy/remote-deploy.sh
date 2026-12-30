#!/usr/bin/env bash
# Roda NA VPS. A versão nova sobe ao lado da atual e só recebe tráfego depois de responder.
#
#   remote-deploy.sh deploy <imagem> <versao>
#   remote-deploy.sh rollback
set -euo pipefail

# Diz ao nginx qual porta está recebendo o tráfego.
UPSTREAM=${UPSTREAM:-/etc/nginx/conf.d/sentinela-upstream.conf}
ENV_DIR=${ENV_DIR:-/etc/sentinela}
TENTATIVAS=${TENTATIVAS:-40}
ESPERA_ANTIGA=${ESPERA_ANTIGA:-5}

porta_atual() {
  grep -oE '127\.0\.0\.1:[0-9]+' "$UPSTREAM" | cut -d: -f2
}

# Os containers se alternam entre as portas 8001 e 8002.
outra_porta() {
  if [ "$1" = "8001" ]; then echo 8002; else echo 8001; fi
}

existe() {
  sudo docker container inspect "sentinela-$1" >/dev/null 2>&1
}

esperar_saude() {
  for _ in $(seq 1 "$TENTATIVAS"); do
    if curl -fsS --max-time 2 "http://127.0.0.1:$1/health" >/dev/null 2>&1; then return 0; fi
    sleep 1
  done
  return 1
}

apontar_nginx() {
  local anterior
  anterior=$(cat "$UPSTREAM")
  echo "upstream sentinela_api { server 127.0.0.1:$1; }" | sudo tee "$UPSTREAM" >/dev/null
  if ! sudo nginx -t || ! sudo systemctl reload nginx; then
    echo "$anterior" | sudo tee "$UPSTREAM" >/dev/null
    echo "nginx recusou a mudança; configuração anterior restaurada" >&2
    return 1
  fi
}

# Para o container sem apagar: ele fica pronto para um rollback.
parar() {
  if existe "$1"; then
    sleep "$ESPERA_ANTIGA" # tempo para as requisições em andamento terminarem
    sudo docker stop "sentinela-$1" >/dev/null
  fi
}

deploy() {
  local imagem=$1 versao=$2 atual nova
  atual=$(porta_atual)
  nova=$(outra_porta "$atual")
  echo "atual: porta $atual | nova: porta $nova ($imagem)"

  sudo docker pull --quiet "$imagem"
  if existe "$nova"; then sudo docker rm -f "sentinela-$nova" >/dev/null; fi

  # 127.0.0.1 na porta é essencial: sem ele, o Docker abre a porta para a internet.
  # FORWARDED_ALLOW_IPS: o nginx chega pela rede do Docker, e não por 127.0.0.1.
  sudo docker run -d --name "sentinela-$nova" \
    --restart unless-stopped \
    -p "127.0.0.1:$nova:8000" \
    --env-file "$ENV_DIR/aws.env" \
    --env-file "$ENV_DIR/otel.env" \
    -e "FORWARDED_ALLOW_IPS=*" \
    --memory 300m \
    --log-opt max-size=10m --log-opt max-file=3 \
    "$imagem" >/dev/null

  if ! esperar_saude "$nova" ||
    ! curl -fsS "http://127.0.0.1:$nova/version" | grep -q "\"version\":\"$versao\""; then
    echo "a versão nova não respondeu como esperado; a atual continua no ar" >&2
    sudo docker logs --tail 40 "sentinela-$nova" >&2 || true
    sudo docker rm -f "sentinela-$nova" >/dev/null
    return 1
  fi

  if ! apontar_nginx "$nova"; then
    sudo docker rm -f "sentinela-$nova" >/dev/null
    return 1
  fi
  parar "$atual"
  sudo docker image prune -af >/dev/null # mantém as imagens dos dois containers
  echo "versão $versao no ar na porta $nova"
}

rollback() {
  local atual anterior
  atual=$(porta_atual)
  anterior=$(outra_porta "$atual")

  if existe "$anterior"; then
    sudo docker start "sentinela-$anterior" >/dev/null
  else
    anterior=8000 # primeiro deploy com Docker: a versão anterior é o serviço backend
  fi

  if [ "$anterior" = "$atual" ] || ! esperar_saude "$anterior"; then
    echo "não há versão anterior respondendo; nada mudou" >&2
    return 1
  fi

  apontar_nginx "$anterior"
  parar "$atual"
  echo "voltou para a porta $anterior"
}

if [ ! -f "$UPSTREAM" ]; then
  echo "falta $UPSTREAM; veja 'Preparar a VPS' no README" >&2
  exit 1
fi

case "${1:-}" in
  deploy) deploy "${2:?informe a imagem}" "${3:?informe a versao}" ;;
  rollback) rollback ;;
  *) echo "uso: $0 deploy <imagem> <versao> | rollback" >&2; exit 2 ;;
esac
