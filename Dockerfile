FROM node:24-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npx vite build
FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN grep -Ev '^(torch|pytest|ruff|matplotlib|seaborn|Flask-SocketIO)==' requirements.txt > runtime.txt && pip install --no-cache-dir -r runtime.txt
COPY app.py engine.py metrics.json ./
COPY migrations migrations
COPY --from=web /web/dist frontend/dist
CMD ["sh","-c","python -m flask db upgrade && python -m flask seed && exec gunicorn -b 0.0.0.0:${PORT:-8000} 'app:create_app()'"]
