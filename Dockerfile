FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd --create-home app && mkdir -p /app/data && chown app /app/data
USER app
ENV DATABASE_PATH=/app/data/orchestris.db PORT=8000
EXPOSE 8000
CMD ["python", "-m", "orchestris_api", "serve"]
