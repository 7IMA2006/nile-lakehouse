FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home runner
COPY src ./src
COPY dbt ./dbt
COPY examples-container.sh /app/examples-container.sh
RUN chmod 755 /app/examples-container.sh
USER 10001
ENV NILE_DATA_DIR=/tmp/nile-data NILE_DUCKDB_PATH=/tmp/nile-data/lakehouse.duckdb DBT_LOG_PATH=/tmp/dbt-logs
ENTRYPOINT ["/app/examples-container.sh"]
