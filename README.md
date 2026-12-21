# Orange Pi DevOps Platform — Gitea, CI/CD, k3s, Prometheus, Grafana

The tools companies run in production, self-hosted on a **4 GB Orange Pi 4 Pro** that is already
busy as my NAS and media server. A push to Git builds, tests, packages and deploys an app to
Kubernetes, and everything (including the security lab) is monitored in Grafana.

```
 git push ──► Gitea (git + container registry + Actions)
                 │  act_runner (host mode, label "pi")
                 ▼
   unit tests ─► docker build (arm64) ─► push localhost:3000/mahima/hello-opi:<sha>
                 ▼
   kubectl apply ─► k3s: Deployment (2 replicas, rolling update, probes, non-root, RO rootfs)
                 ▼
   smoke test GET :30080 must return the new version
                                   ┌───────────────────────────────────────────┐
 node-exporter ─┐                  │ Grafana "Orange Pi — Ops + SOC" (23 panels)│
 seclab-exporter├─► Prometheus ───►│ temp, CPU, RAM, swap, disks                │
 gitea /metrics ┘   (7 d, 1 GB)    │ honeypot logins, IDS alerts, ATT&CK        │
                                   │ Gitea repos/users, scrape health           │
                                   └───────────────────────────────────────────┘
```

## Contents

| Path | What |
|---|---|
| `docker-compose.yml` | Gitea (rootless, SQLite, Actions + packages + metrics on), Prometheus, Grafana, node-exporter, seclab-exporter. Every service memory-capped and pinned to the A55 little cores. |
| `setup-devops.sh` | No-sudo bootstrap: random secrets in `.env` (600), start stack, create Gitea admin, runner token. |
| `prometheus/prometheus.yml` | Scrapes node, security exporter, Gitea (bearer token from file). |
| `grafana/provisioning/` + `make_dashboard.py` | Datasource and **dashboard as code** (Python generates the JSON). |
| `exporter/seclab_exporter.py` | Standard-library Prometheus exporter for Cowrie + Suricata logs (read-only, non-root, read-only FS). |
| `prepare-runner.sh` | Pulls the `act_runner` binary out of its official image, sets host-mode labels, registers it. |
| `install-k3s-runner.sh` | (sudo) k3s with traefik/servicelb/metrics-server off, kubelet memory reservations, a systemd `MemoryHigh`/`CPUQuota` drop-in, local registry mirror; runner as a systemd service. |
| `bootstrap-pipeline.sh` | Creates the `hello-opi` repo via the Gitea API, a scoped registry token as an Actions secret, pushes the app. |
| `hello-opi/` | Sample service: app, unit tests, Dockerfile, k8s manifest, `.gitea/workflows/ci.yaml`. |

## Design decisions (and why)

* **Host-mode runner instead of Docker-in-Docker.** The default runner images are 1 GB+ Ubuntu images; on a 4 GB board and mobile data that is a non-starter. Host mode reuses the Pi's own `docker`, `kubectl` and Python. Trade-off: CI jobs run as the unprivileged `orangepi` user on the host, acceptable for a single-owner lab and documented.
* **`localhost:3000` as registry name.** Docker treats `localhost` registries as insecure-allowed, and k3s gets a matching `registries.yaml` mirror, so no TLS certificates are needed inside the box while the registry is still authenticated (scoped token + `imagePullSecret`).
* **k3s trimmed.** No Traefik/ServiceLB/metrics-server (NodePort is enough), `system-reserved` and `eviction-hard` so Kubernetes evicts its own pods before the NAS gets OOM-killed, and it can be stopped between demos (`systemctl stop k3s`).
* **Little-core pinning.** All lab containers use `cpuset 0-5`; the two A76 cores stay free for Immich/Jellyfin. Earlier, an unpinned Immich drove the CPU to 87 °C.
* **Secrets never in git.** `.env`, tokens and admin password files are generated on the box with `umask 077` and ignored.

## Measured footprint (Orange Pi 4 Pro, 4 GB)

| Service | RAM |
|---|---|
| Gitea | ~137 MB |
| Grafana | ~200 MB |
| Prometheus | ~47 MB |
| node-exporter / seclab-exporter | ~17 MB each |

Part of my Orange Pi home-lab portfolio: [homelab overview](https://github.com/mahimaransara/orangepi-4-pro-homelab) ·
[SOC lab](https://github.com/mahimaransara/orangepi-soc-lab) · [MCP server](https://github.com/mahimaransara/orangepi-mcp-server).
