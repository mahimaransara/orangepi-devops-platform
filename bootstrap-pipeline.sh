#!/bin/bash
# Lab 3 (no sudo, after install-k3s-runner.sh): creates the hello-opi repo in Gitea with a
# registry token secret and pushes the sample app, which triggers the first CI/CD run.
set -e
cd "$(dirname "$0")"
G=http://localhost:3000; ADMIN=mahima; PW=$(sed -n 's/^password: //p' gitea-admin.txt)
api() { curl -sf -u "$ADMIN:$PW" -H 'Content-Type: application/json' "$@"; }
if [ ! -f .registry-token ]; then
  api -X POST "$G/api/v1/users/$ADMIN/tokens" -d '{"name":"ci-registry","scopes":["write:package","read:repository"]}' \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["sha1"])' > .registry-token; chmod 600 .registry-token
fi
api -X POST "$G/api/v1/user/repos" -d '{"name":"hello-opi","private":true,"default_branch":"main","description":"CI/CD demo: Gitea Actions -> registry -> k3s"}' >/dev/null || true
python3 -c 'import json,sys; print(json.dumps({"data": open(".registry-token").read().strip()}))' \
  | api -X PUT "$G/api/v1/repos/$ADMIN/hello-opi/actions/secrets/REGISTRY_TOKEN" -d @- >/dev/null
rm -rf /tmp/hello-opi && cp -r hello-opi /tmp/hello-opi && cd /tmp/hello-opi
git init -q -b main && git add -A && git -c user.name="Mahima" -c user.email=admin@opi.lab commit -qm "hello-opi: app, tests, Dockerfile, k8s manifest, CI/CD workflow"
git push -q -f "http://$ADMIN:$PW@localhost:3000/$ADMIN/hello-opi.git" main
echo "Pushed. Watch: $G/$ADMIN/hello-opi/actions"
