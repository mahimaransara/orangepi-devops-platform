# hello-opi

Demo service for the Orange Pi DevOps lab. Every push to `main` runs the Gitea Actions
pipeline in `.gitea/workflows/ci.yaml`: unit tests → Docker build → push to the Gitea
container registry → rolling update on k3s → smoke test against the NodePort (30080).
