FROM python:3.12-alpine
WORKDIR /app
COPY app.py .
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} PORT=8080
USER 1000:1000
EXPOSE 8080
HEALTHCHECK CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1
CMD ["python", "-u", "app.py"]
