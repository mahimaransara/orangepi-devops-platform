#!/bin/bash
# Lab 3, part 2 (needs sudo): k3s (lightweight Kubernetes) + the Gitea Actions runner service.
# Run: sudo bash ~/labs/devops/install-k3s-runner.sh
# Undo k3s completely: sudo /usr/local/bin/k3s-uninstall.sh
set -e
cd "$(dirname "$0")"
U=orangepi; H=/home/$U
AVAIL=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
echo "RAM available now: ${AVAIL} MB (k3s needs ~450 MB)"
[ "$AVAIL" -lt 600 ] && echo "!! RAM අඩුයි. Immich ML වගේ දෙයක් නවත්තලා ආයෙ run කරන්න." && exit 1

# ---- k3s: small footprint, no ingress/LB/metrics-server, can pull from the local Gitea registry ----
mkdir -p /etc/rancher/k3s
cat > /etc/rancher/k3s/config.yaml <<'EOF'
node-name: orangepi
write-kubeconfig-mode: "0600"
disable: [traefik, servicelb, metrics-server]
kubelet-arg:
  - "system-reserved=memory=256Mi"
  - "eviction-hard=memory.available<150Mi"
  - "max-pods=30"
EOF
cat > /etc/rancher/k3s/registries.yaml <<'EOF'
mirrors:
  "localhost:3000":
    endpoint: ["http://localhost:3000"]
EOF
if ! command -v k3s >/dev/null; then
  curl -sfL https://get.k3s.io | INSTALL_K3S_CHANNEL=stable sh -
fi
mkdir -p /etc/systemd/system/k3s.service.d
cat > /etc/systemd/system/k3s.service.d/limits.conf <<'EOF'
[Service]
CPUQuota=150%
MemoryHigh=700M
EOF
systemctl daemon-reload && systemctl restart k3s
echo "Waiting for the node..."
for i in $(seq 1 60); do k3s kubectl get node orangepi 2>/dev/null | grep -q " Ready" && break; sleep 3; done
k3s kubectl get nodes
install -d -o $U -g users -m 700 $H/.kube
install -o $U -g users -m 600 /etc/rancher/k3s/k3s.yaml $H/.kube/config

# ---- Gitea Actions runner as a service (host mode, runs as orangepi, capacity 1) ----
cat > /etc/systemd/system/gitea-runner.service <<EOF
[Unit]
Description=Gitea Actions runner (host mode)
After=docker.service k3s.service network-online.target
[Service]
User=$U
Group=users
WorkingDirectory=$H/labs/devops/runner
ExecStart=$H/labs/devops/runner/act_runner daemon --config $H/labs/devops/runner/config.yaml
Environment=HOME=$H
Restart=always
RestartSec=10
Nice=5
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload && systemctl enable --now gitea-runner
sleep 3
systemctl is-active gitea-runner && echo "✅ k3s + runner ready. Claude can now run bootstrap-pipeline.sh (no sudo)."
echo "Demo ඉවර වුණාම RAM ඕනෙ නම්: sudo systemctl stop k3s   |  ආයෙ: sudo systemctl start k3s"
