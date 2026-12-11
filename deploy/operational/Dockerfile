FROM python:3.10.20-slim-bookworm@sha256:019e31cc1f52e4139d338bca44f27b71339a9da261738fd80fab9cf4595152fc
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 tzdata \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-operational.txt ./
RUN pip install --no-cache-dir -r requirements-operational.txt && pip check
RUN mkdir -p /state && chown 10001:10001 /state
COPY laia_flights/ laia_flights/
COPY laia_operational/ laia_operational/
COPY configs/flight_features.json configs/flight_features.json
COPY operational_wsgi.py .
COPY scripts/ scripts/
USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["gunicorn", "--workers", "1", "--threads", "1", "--timeout", "120", "--bind", "0.0.0.0:8000", "operational_wsgi:create_application()"]
