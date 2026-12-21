#!/bin/bash
# Lab 3 (no sudo): get the act_runner binary out of its official image and register it with Gitea.
set -e
cd "$(dirname "$0")"; mkdir -p runner; cd runner
if [ ! -x act_runner ]; then
  docker pull -q gitea/act_runner:latest >/dev/null
  id=$(docker create gitea/act_runner:latest); docker cp "$id":/usr/local/bin/act_runner ./act_runner; docker rm "$id" >/dev/null
  chmod +x act_runner
fi
./act_runner --version
if [ ! -f config.yaml ]; then
  ./act_runner generate-config > config.yaml
  # capacity 1 (small board) and host-mode labels instead of the default Ubuntu container images
  python3 -c '
import re
s = open("config.yaml").read()
s = re.sub(r"(?m)^  capacity: .*", "  capacity: 1", s)
s = re.sub(r"(?ms)^  labels:\n(    - \".*?\"\n)+", "  labels:\n    - \"pi:host\"\n    - \"linux-arm64:host\"\n", s)
open("config.yaml", "w").write(s)'
fi
[ -f .runner ] || ./act_runner register --no-interactive --config config.yaml --instance http://localhost:3000 \
    --token "$(cat ../runner-token)" --name orangepi --labels "pi:host,linux-arm64:host"
echo "registered"
