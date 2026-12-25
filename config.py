import os

# Ollama menjadi satu-satunya AI engine CARGO.
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "cargo:latest")
