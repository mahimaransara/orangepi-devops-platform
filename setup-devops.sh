#!/bin/bash
# Lab 3, part 1 (no sudo): Gitea + Prometheus + Grafana + exporters in Docker.
# Run: bash ~/labs/devops/setup-devops.sh
set -e
cd "$(dirname "$0")"
umask 077
if [ ! -f .env ]; then
  echo "GRAFANA_ADMIN_PASSWORD=$(openssl rand -base64 18 | tr -d '/+=')" > .env
  echo "GITEA_METRICS_TOKEN=$(openssl rand -hex 24)" >> .env
fi
. ./.env
printf '%s' "$GITEA_METRICS_TOKEN" > prometheus/gitea_token; chmod 644 prometheus/gitea_token
umask 022
mkdir -p gitea/data gitea/config
docker compose up -d
echo "Waiting for Gitea..."
for i in $(seq 1 60); do curl -sf http://127.0.0.1:3000/api/healthz >/dev/null && break; sleep 3; done
if [ ! -f gitea-admin.txt ]; then
  PW=$(openssl rand -base64 15 | tr -d '/+=')
  docker exec gitea gitea admin user create --admin --username mahima --password "$PW" \
     --email admin@opi.lab --must-change-password=false >/dev/null
  (umask 077; printf 'Gitea admin\nuser: mahima\npassword: %s\n' "$PW" > gitea-admin.txt)
fi
if [ ! -f runner-token ]; then
  (umask 077; docker exec gitea gitea actions generate-runner-token > runner-token)
fi
echo "OK: Gitea http://<pi>:3000 (login in gitea-admin.txt), Grafana http://<pi>:3002 (admin / see .env)"
