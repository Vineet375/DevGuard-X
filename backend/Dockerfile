FROM python:3.13-slim
WORKDIR /opt/devguard
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DEVGUARD_CONTAINER=1 DEVGUARD_MODE=demo
COPY backend/requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip check \
    && useradd -m devguard && mkdir .data && chown devguard .data
COPY backend/app backend/app
COPY backend/requirements.txt backend/requirements.txt
COPY demo demo
WORKDIR /opt/devguard/backend
USER devguard
RUN python -I -m bandit --version && ruff --version && python -I -m pip_audit --version
CMD ["python", "-m", "app"]
