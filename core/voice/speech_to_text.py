"""Client helper for server-side faster-whisper transcription."""
from pathlib import Path

import requests


def _detail(response):
    try:
        payload = response.json()
        return str(payload.get("detail") or payload.get("message") or response.text)
    except Exception:
        return response.text or f"HTTP {response.status_code}"


def transcribe(server_url, token, audio_path, timeout=180):
    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(f"File audio tidak ditemukan: {path}")
    if path.stat().st_size == 0:
        raise ValueError("File audio kosong.")

    url = server_url.rstrip("/") + "/speech/transcribe"
    headers = {"X-API-Key": token} if token else {}
    try:
        with path.open("rb") as audio:
            response = requests.post(
                url,
                files={"audio": (path.name, audio, "application/octet-stream")},
                headers=headers,
                timeout=timeout,
            )
        if not response.ok:
            raise RuntimeError(f"Transkripsi gagal ({response.status_code}): {_detail(response)}")
        text = str(response.json().get("text", "")).strip()
        if not text:
            raise RuntimeError("Server tidak menemukan ucapan dalam rekaman.")
        return text
    except requests.Timeout as exc:
        raise RuntimeError("Server Voice terlalu lama memproses audio (timeout).") from exc
    except requests.ConnectionError as exc:
        raise RuntimeError("Tidak dapat terhubung ke server Voice. Periksa URL dan jaringan.") from exc
