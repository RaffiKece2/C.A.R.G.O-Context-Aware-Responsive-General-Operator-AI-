"""Server FastAPI untuk C.A.R.G.O (Chat + Vision Model Download + Health Check)."""
from __future__ import annotations

import base64
import os
import tempfile
import sys
import uuid
import shutil
import subprocess
from pathlib import Path
from typing import Optional

import requests
from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile, File
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

# Pastikan package core dapat diimpor saat server dijalankan dari folder mobile.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.agent_mobile import AgentMobile

# ==========================================
# KONFIGURASI SERVER & OLLAMA (CARGO)
# ==========================================

HOST = os.getenv("CARGO_HOST", "0.0.0.0")
PORT = int(os.getenv("CARGO_PORT", "8001"))
API_TOKEN = os.getenv("CARGO_API_TOKEN", "C.A.R.G.Obyraffi")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "cargo")
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "180"))

BASE_DIR = Path(__file__).resolve().parent
MODEL_CANDIDATES = (
    BASE_DIR / "yolo11n.pt",
    BASE_DIR / "yolov8n.pt",
)


def _resolve_yolo_model_path() -> Optional[Path]:
    env_path = os.getenv("CARGO_YOLO_MODEL_PATH", "").strip()
    if env_path:
        p = Path(env_path)
        if p.exists() and p.is_file():
            return p
    for cand in MODEL_CANDIDATES:
        if cand.exists() and cand.is_file():
            return cand
    return None


# ==========================================
# MODEL DATA
# ==========================================

class ChatRequest(BaseModel):
    message: str = ""
    user_id: str = "USER-001"
    user_name: str = "Pengguna"
    session_id: str = ""
    image_base64: Optional[str] = None
    image_name: Optional[str] = None
    image_mime: Optional[str] = None


class ChatResponse(BaseModel):
    success: bool = True
    response: str = ""
    detail: Optional[str] = None


# ==========================================
# AUTENTIKASI
# ==========================================

def verify_api_key(x_api_key: Optional[str] = Header(default=None)):
    if not x_api_key or x_api_key.strip() != API_TOKEN:
        raise HTTPException(status_code=401, detail="API token tidak valid.")
    return True


# ==========================================
# PEMANGGILAN MODEL CARGO (OLLAMA)
# ==========================================

def _call_cargo_ollama(
    prompt: str,
    user_name: str = "Pengguna",
    image_base64: Optional[str] = None,
) -> str:
    system_prompt = (

        f"Pengguna bernama {user_name or 'Pengguna'}. "
 
    )

    clean_b64: Optional[str] = None
    if image_base64:
        b64_part = image_base64.split(",", 1)[-1].strip()
        try:
            base64.b64decode(b64_part, validate=True)
            clean_b64 = b64_part
        except Exception as exc:
            raise ValueError(f"Format image_base64 tidak valid: {exc}") from exc

    # Gunakan endpoint /api/chat Ollama (mendukung images array untuk model vision)
    msg_obj = {
        "role": "user",
        "content": prompt.strip() or "Tolong jelaskan gambar ini.",
    }
    if clean_b64:
        msg_obj["images"] = [clean_b64]

    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            msg_obj,
        ],
        "stream": False,
    }

    resp = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json=payload,
        timeout=OLLAMA_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()

    message_obj = data.get("message") or {}
    content = str(message_obj.get("content") or data.get("response") or "").strip()
    if not content:
        raise RuntimeError("Model CARGO tidak mengembalikan teks jawaban.")
    return content


# ==========================================
# APLIKASI FASTAPI
# ==========================================

app = FastAPI(title="C.A.R.G.O Server", version="1.1.0")


# ==========================================
# VOICE CONFIGURATION
# ==========================================
_WHISPER_MODEL = None

# Model suara dipatok ke file Indo Goreng yang disediakan pengguna.
# CARGO_PIPER_MODEL lama sengaja tidak digunakan agar tidak kembali ke model lama.
PIPER_MODEL_DEFAULT = (
    PROJECT_ROOT
    / "core"
    / "voice"
    / "models"
    / "piper"
    / "indo_goreng.onnx"
)


# Diagnostik startup agar model aktif terlihat langsung di terminal.
print(f"[CARGO VOICE] Model Piper yang dipakai: {PIPER_MODEL_DEFAULT}")
if not PIPER_MODEL_DEFAULT.is_file():
    print("[CARGO VOICE] PERINGATAN: file indo_goreng.onnx belum ditemukan.")


def _resolve_piper_model_path() -> Optional[Path]:
    candidate = PIPER_MODEL_DEFAULT.resolve()
    if candidate.is_file():
        return candidate
    return None



def _resolve_piper_binary() -> Optional[str]:
    configured = os.getenv("CARGO_PIPER_BIN", "piper").strip() or "piper"
    candidate = Path(configured).expanduser()
    if candidate.is_file():
        return str(candidate.resolve())
    return shutil.which(configured)


def _get_whisper_model():
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise HTTPException(
                status_code=503,
                detail="faster-whisper belum terpasang pada komputer server.",
            ) from exc
        model_name = os.getenv("CARGO_WHISPER_MODEL", "base")
        device = os.getenv("CARGO_WHISPER_DEVICE", "cpu")
        compute = os.getenv("CARGO_WHISPER_COMPUTE", "int8")
        try:
            _WHISPER_MODEL = WhisperModel(
                model_name, device=device, compute_type=compute
            )
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Gagal memuat model faster-whisper: {exc}",
            ) from exc
    return _WHISPER_MODEL


class SpeechRequest(BaseModel):
    text: str


@app.post("/speech/transcribe")
def speech_transcribe(
    audio: UploadFile = File(...),
    _auth: bool = Depends(verify_api_key),
):
    suffix = Path(audio.filename or "recording.wav").suffix.lower()
    if suffix not in {".wav", ".m4a", ".mp3", ".aac", ".ogg", ".webm", ".mp4"}:
        suffix = ".audio"
    tmp_path = None
    try:
        content = audio.file.read()
        if not content:
            raise HTTPException(status_code=400, detail="File audio kosong.")
        if len(content) > 40 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Ukuran audio melebihi 40 MB.")
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = tmp.name

        model = _get_whisper_model()
        segments, info = model.transcribe(
            tmp_path, language="id", vad_filter=True
        )
        recognized = " ".join(segment.text.strip() for segment in segments).strip()
        if not recognized:
            raise HTTPException(
                status_code=422,
                detail="Ucapan tidak terdeteksi. Coba bicara lebih jelas dan lebih lama.",
            )
        return {
            "success": True,
            "text": recognized,
            "language": getattr(info, "language", "id"),
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Transkripsi gagal: {exc}"
        ) from exc
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        try:
            audio.file.close()
        except Exception:
            pass


@app.post("/speech/synthesize")
def speech_synthesize(
    req: SpeechRequest,
    _auth: bool = Depends(verify_api_key),
):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Teks TTS kosong.")
    if len(text) > 5000:
        raise HTTPException(status_code=413, detail="Teks TTS maksimal 5000 karakter.")

    model_path = _resolve_piper_model_path()
    if model_path is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "Model suara CARGO (indo_goreng.onnx) tidak ditemukan. "
                f"Letakkan file di: {PIPER_MODEL_DEFAULT}. "
                "CARGO_PIPER_MODEL lama sengaja diabaikan agar model suara "
                "tidak tertimpa konfigurasi sebelumnya."
            ),
        )

    config_path = Path(str(model_path) + ".json")
    if not config_path.is_file():
        raise HTTPException(
            status_code=503,
            detail=f"Konfigurasi model Piper tidak ditemukan: {config_path.name}",
        )

    piper_bin = _resolve_piper_binary()
    if not piper_bin:
        raise HTTPException(
            status_code=503,
            detail=(
                "Executable Piper tidak ditemukan. Instal Piper pada komputer "
                "server atau atur CARGO_PIPER_BIN ke lokasi executable."
            ),
        )

    fd, output_path = tempfile.mkstemp(prefix="cargo_piper_", suffix=".wav")
    os.close(fd)
    try:
        result = subprocess.run(
            [
                piper_bin,
                "--model", str(model_path),
                "--config", str(config_path),
                "--output_file", output_path,
            ],
            input=text,
            text=True,
            capture_output=True,
            timeout=90,
            check=False,
        )
        if result.returncode != 0:
            error = (result.stderr or result.stdout or "Piper gagal.").strip()
            raise RuntimeError(error[-1500:])
        if not os.path.isfile(output_path) or os.path.getsize(output_path) < 44:
            raise RuntimeError("Piper tidak menghasilkan file WAV yang valid.")
        with open(output_path, "rb") as wav_file:
            wav_data = wav_file.read()
        if not wav_data.startswith(b"RIFF") or wav_data[8:12] != b"WAVE":
            raise RuntimeError("Output Piper bukan file WAV yang valid.")
        return Response(
            content=wav_data,
            media_type="audio/wav",
            headers={"Content-Disposition": 'inline; filename="cargo_voice.wav"'},
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(
            status_code=504, detail="Piper melewati batas waktu sintesis 90 detik."
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Sintesis suara gagal: {exc}"
        ) from exc
    finally:
        try:
            os.unlink(output_path)
        except OSError:
            pass


@app.get("/health")
def health_check(_auth: bool = Depends(verify_api_key)):
    ollama_ok = False
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        ollama_ok = r.status_code == 200
    except Exception:
        ollama_ok = False

    model_file = _resolve_yolo_model_path()
    piper_model = _resolve_piper_model_path()
    piper_binary = _resolve_piper_binary()
    return {
        "status": "online",
        "model": OLLAMA_MODEL,
        "ollama_reachable": ollama_ok,
        "yolo_model_available": model_file is not None,
        "yolo_model_name": model_file.name if model_file else None,
        "piper_available": bool(piper_model and piper_binary),
        "piper_model": piper_model.name if piper_model else None,
        "whisper_configured": bool(os.getenv("CARGO_WHISPER_MODEL", "base")),
    }


@app.get("/vision/model")
def download_vision_model(_auth: bool = Depends(verify_api_key)):
    model_path = _resolve_yolo_model_path()
    if model_path is None:
        raise HTTPException(
            status_code=404,
            detail="File model YOLO (yolo11n.pt / yolov8n.pt) belum tersedia di server.",
        )
    return FileResponse(
        path=str(model_path),
        filename=model_path.name,
        media_type="application/octet-stream",
    )


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest, _auth: bool = Depends(verify_api_key)):
    if not (req.message or "").strip() and not req.image_base64:
        raise HTTPException(status_code=400, detail="Pesan atau gambar harus diisi.")

    try:
        session_id = (req.session_id or "").strip() or f"{req.user_id}-{uuid.uuid4().hex}"
        images = []
        if req.image_base64:
            # AgentMobile/OllamaClient menerima base64 tanpa prefix data URI.
            images = [req.image_base64]

        agent = AgentMobile(
            user_name=req.user_name or "Pengguna",
            session_id=session_id,
        )
        reply = agent.chat(req.message, images=images)
        return ChatResponse(success=True, response=reply)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Gagal menghubungi layanan CARGO/Ollama: {exc}",
        ) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=HOST, port=PORT)