FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV BACKEND_URL=http://127.0.0.1:8080

COPY backend/requirements.txt ./requirements.txt
COPY mcp-server/requirements.txt ./requirements-mcp.txt
RUN pip install --no-cache-dir -r requirements.txt -r requirements-mcp.txt

COPY backend/app ./app
COPY backend/init_db.py .
COPY mcp-server/mcp_server ./mcp_server
COPY docs/03-podatkovni-model.md ./docs/03-podatkovni-model.md

EXPOSE 8080
CMD ["uvicorn", "mcp_server.asgi:build", "--factory", "--host", "0.0.0.0", "--port", "8080"]
