FROM python:3.13-slim
WORKDIR /opt/devguard
COPY backend/requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && useradd -m devguard && mkdir .data && chown devguard .data
COPY backend/app backend/app
COPY demo demo
USER devguard
CMD ["python","-m","uvicorn","app.main:app","--app-dir","backend","--host","0.0.0.0","--port","8000"]
