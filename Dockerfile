# Builds the whole Multi-Agent AI System (FastAPI backend + React frontend)
# into a single container that serves both from one port -- this is what
# lets it run as a Hugging Face Docker Space, which only exposes one port.
#
# Stage 1 builds the React app; Stage 2 is the Python runtime that serves
# the built assets from backend/main.py's StaticFiles mount, alongside the
# /api/* routes.

# ---- Stage 1: build the React frontend ----
FROM node:20-slim AS frontend-build
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: Python backend, serving the built frontend ----
FROM python:3.11-slim

# Hugging Face Spaces run containers as a non-root user; this mirrors
# their documented Docker Space pattern (see huggingface.co/docs/hub/spaces-sdks-docker).
RUN useradd -m -u 1000 user
WORKDIR /app

COPY --chown=user requirements.txt requirements.txt
RUN pip install --no-cache-dir --upgrade -r requirements.txt

COPY --chown=user agents/ agents/
COPY --chown=user tools/ tools/
COPY --chown=user memory/ memory/
COPY --chown=user workflows/ workflows/
COPY --chown=user backend/ backend/
COPY --chown=user --from=frontend-build /frontend/dist ./frontend/dist

USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

# Hugging Face Docker Spaces default to exposing port 7860 (see app_port
# in README.md's Space config block).
EXPOSE 7860
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "7860"]
