# NOT TESTED IN THE SANDBOX: the submission runs with `python run.py` on the host.
# Single-process image: FastAPI serves the API and the pre-built frontend.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# Backend deps first so Docker layer caching survives frontend-only changes.
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Frontend is pre-built and committed (frontend/dist), so no Node stage is needed.
COPY backend backend
COPY frontend/dist frontend/dist
COPY run.py README.md ./

EXPOSE 8000
# run.py picks PORT, creates backend/data and starts uvicorn on 0.0.0.0
CMD ["python", "run.py", "serve"]
