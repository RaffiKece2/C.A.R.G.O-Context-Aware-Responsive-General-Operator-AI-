"""Client helper for server-side Piper synthesis."""
import requests


def _detail(response):
    try:
        payload = response.json()
        return str(payload.get("detail") or payload.get("message") or response.text)
    except Exception:
        return response.text or f"HTTP {response.status_code}"


def synthesize(server_url, token, text, timeout=120):
    text = str(text or "").strip()
    if not text:
        raise ValueError("Teks untuk TTS kosong.")
    headers = {"X-API-Key": token} if token else {}
    try:
        response = requests.post(
            server_url.rstrip("/") + "/speech/synthesize",
            json={"text": text},
            headers=headers,
            timeout=timeout,
        )
        if not response.ok:
            raise RuntimeError(f"Sintesis Piper gagal ({response.status_code}): {_detail(response)}")
        data = response.content
        if len(data) < 44 or not data.startswith(b"RIFF") or data[8:12] != b"WAVE":
            raise RuntimeError("Server TTS tidak mengirim file WAV yang valid.")
        return data
    except requests.Timeout as exc:
        raise RuntimeError("Piper terlalu lama menghasilkan suara (timeout).") from exc
    except requests.ConnectionError as exc:
        raise RuntimeError("Tidak dapat terhubung ke server Piper. Periksa URL dan jaringan.") from exc
