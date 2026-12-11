FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d
ENV PYTHONDONTWRITEBYTECODE=1     PYTHONUNBUFFERED=1     OPENBLAS_NUM_THREADS=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY flight_app.py .
COPY laia_flights/ laia_flights/
COPY laia_operational/ laia_operational/
COPY configs/flight_features.json configs/flight_features.json
# The flight predictor keeps the historical packaged path used by release checks.
COPY model_data/model.pkl model_data/model.pkl
USER 10001:10001
EXPOSE 8000
CMD ["python", "flight_app.py", "--model", "model_data/model.pkl", "--host", "0.0.0.0", "--port", "8000"]
