# SPAR backend for Render (or any Docker host). Built from the repo root because
# backend/app/paths.py finds data/, demo/ and prompts/ relative to it.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# g++ compiles the students' C++ (and our ref/brute solutions)
RUN apt-get update \
 && apt-get install -y --no-install-recommends g++ \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

COPY backend/ backend/
COPY data/ data/
COPY demo/ demo/
COPY prompts/ prompts/
COPY scripts/ scripts/

# Run as an unprivileged user: user code is executed on this box, and RLIMIT_NPROC
# only applies to non-root users. backend/.cache and backend/.data must be writable.
RUN useradd --create-home --uid 10001 spar \
 && mkdir -p backend/.cache backend/.data demo/generated \
 && chown -R spar:spar /app
USER spar

WORKDIR /app/backend
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
