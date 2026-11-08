FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-experiments.txt requirements-tracking.txt /opt/laia/
RUN pip install --no-cache-dir -r /opt/laia/requirements-experiments.txt -r /opt/laia/requirements-tracking.txt
WORKDIR /work
