FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY simworkbench ./simworkbench
RUN python -m pip install --upgrade pip && python -m pip install .
RUN useradd --create-home --uid 10001 appuser && mkdir -p /app/.simworkbench/runs && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
CMD ["uvicorn", "simworkbench.api:app", "--host", "0.0.0.0", "--port", "8000"]
