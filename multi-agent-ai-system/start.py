"""
Entry point for the Hugging Face Space (Gradio SDK).

Docker Spaces require a paid plan on some accounts; this sidesteps that
entirely using the same trick as Hugging Face's own official template
(huggingface.co/spaces/templates/fastapi-uvicorn): declare `sdk: gradio`
in README.md (which is free and just gives us a plain Python environment
with `requirements.txt` installed -- nothing here actually uses Gradio),
then have this script launch our real FastAPI app with uvicorn on the
port Spaces expects (7860). backend/main.py serves both the API and the
pre-built React frontend (frontend/dist) from that same port.
"""

import subprocess

subprocess.run("uvicorn backend.main:app --host 0.0.0.0 --port 7860", shell=True)
