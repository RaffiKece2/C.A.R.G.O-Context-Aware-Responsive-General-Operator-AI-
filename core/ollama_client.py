from collections.abc import Mapping, Sequence
import os
from typing import Any

try:
    import ollama
except ImportError:
    ollama = None


class OllamaClient:
    """Client Ollama lokal untuk seluruh percakapan dan analisis gambar CARGO."""

    def __init__(self):
        self.model = os.getenv("OLLAMA_MODEL", "cargo")
        self.host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
        self.client = ollama.Client(host=self.host) if ollama is not None else None

    def check_connection(self):
        if self.client is None:
            return False
        try:
            self.client.list()
            return True
        except Exception as error:
            print(f"[OLLAMA] Koneksi gagal: {error}")
            return False

    def chat(self, messages: Sequence[Mapping[str, Any]], images=None) -> str:
        if self.client is None:
            raise RuntimeError(
                "Library Ollama belum terpasang. Jalankan: py -m pip install ollama"
            )

        request_messages: list[dict[str, Any]] = [
            dict(message) for message in messages
        ]

        if images:
            image_data: list[str] = []
            for item in images:
                if isinstance(item, Mapping):
                    raw_b64 = str(item.get("base64") or item.get("b64") or "")
                elif isinstance(item, str):
                    raw_b64 = item
                else:
                    raw_b64 = ""

                raw_b64 = raw_b64.strip()
                if "," in raw_b64 and raw_b64.lower().startswith("data:"):
                    raw_b64 = raw_b64.split(",", 1)[1].strip()
                if raw_b64:
                    image_data.append(raw_b64)

            if image_data:
                for message in reversed(request_messages):
                    if message.get("role") == "user":
                        message["images"] = image_data
                        break

        try:
            response = self.client.chat(
                model=self.model,
                messages=request_messages,
                stream=False,
            )
        except Exception as error:
            raise RuntimeError(
                f"Gagal menghubungi Ollama di {self.host} "
                f"dengan model {self.model}: {error}"
            ) from error

        message_obj = getattr(response, "message", None)
        if message_obj is not None:
            content = getattr(message_obj, "content", "") or ""
        elif isinstance(response, Mapping):
            msg_dict = response.get("message")
            content = str(msg_dict.get("content", "")) if isinstance(msg_dict, Mapping) else ""
        else:
            content = ""

        if not content.strip():
            raise RuntimeError("Ollama mengembalikan jawaban kosong.")
        return content

    def close(self):
        close = getattr(self.client, "close", None)
        if callable(close):
            close()
