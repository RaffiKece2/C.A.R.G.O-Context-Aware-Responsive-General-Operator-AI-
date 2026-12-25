import uuid
import json

from pathlib import Path
from datetime import datetime, timezone
from typing import TypedDict

from core.ollama_client import OllamaClient
from core.memory_mobile import MemoryMobile
from core.browser import BrowserController
from core.desktop import DesktopController
from core.system_status import get_system_status


# ==========================================
# EMOTION DATA TYPES
# ==========================================

class EmotionState(TypedDict):
    current: str
    intensity: float


class EmotionRule(TypedDict):
    emotion: str
    intensity: float
    keywords: list[str]


# ==========================================
# CARGO AGENT
# ==========================================

class AgentMobile:

    def __init__(self, user_name="User", session_id=None):

        self.user_name = user_name

        # Semua permintaan AI diproses oleh Ollama lokal.
        self.ollama = OllamaClient()
        self.ollama_messages = []
        self.last_engine = "none"
        self.memory = MemoryMobile()

        # Browser Automation
        self.browser = BrowserController()

        # Desktop Automation
        self.desktop = DesktopController()

        # Emotional State
        self.emotion: EmotionState = {
            "current": "calm",
            "intensity": 0.5
        }

        self.session_id = str(session_id or uuid.uuid4())

        # Gunakan kembali session yang sama agar konteks tidak hilang
        # setiap kali server menerima HTTP request baru.
        self.memory.start_session(self.session_id)

        # Load Skill
        self.skill = self.load_skill()

        print("[AGENT MOBILE] CARGO berhasil diinisialisasi.")

    # ======================================
    # SYSTEM MONITOR
    # ======================================

    def get_device_status(self):

        try:

            status = get_system_status()

            battery = status["battery"]
            wifi = status["wifi"]
            bluetooth = status["bluetooth"]

            return {
                "battery": {
                    "available": battery["available"],
                    "percent": battery["percent"],
                    "status": battery["status"]
                },

                "wifi": {
                    "connected": wifi["connected"],
                    "ssid": wifi["ssid"],
                    "status": wifi["status"]
                },

                "bluetooth": {
                    "available": bluetooth["available"],
                    "enabled": bluetooth["enabled"],
                    "status": bluetooth["status"]
                }
            }

        except Exception as error:

            print(f"[SYSTEM MONITOR ERROR] {error}")

            return {
                "error": "Tidak dapat membaca status perangkat."
            }

    # ======================================
    # SYSTEM STATUS COMMAND
    # ======================================

    def execute_system_command(self, prompt):

        text = prompt.lower()

        keywords = [
            "status komputer",
            "status laptop",
            "status baterai",
            "persentase baterai",
            "berapa baterai",
            "kondisi baterai",
            "status wifi",
            "status wi-fi",
            "wifi terhubung",
            "wifi tersambung",
            "status bluetooth",
            "bluetooth aktif",
            "kondisi komputer",
            "kondisi laptop",
            "status perangkat"
        ]

        if not any(keyword in text for keyword in keywords):
            return None

        status = self.get_device_status()

        if "error" in status:
            return status["error"]

        battery = status["battery"]
        wifi = status["wifi"]
        bluetooth = status["bluetooth"]

        details = []

        if battery["available"]:

            details.append(
                f"Baterai: {battery['percent']}%, "
                f"status {battery['status']}."
            )

        else:

            details.append(
                "Informasi baterai tidak tersedia."
            )

        if wifi["connected"]:

            details.append(
                f"Wi-Fi terhubung ke jaringan "
                f"{wifi['ssid']}."
            )

        else:

            details.append(
                "Wi-Fi tidak sedang terhubung."
            )

        if bluetooth["status"] == "ACTIVE":

            details.append(
                "Bluetooth sedang aktif."
            )

        elif bluetooth["status"] == "OFF":

            details.append(
                "Bluetooth sedang mati."
            )

        else:

            details.append(
                "Status Bluetooth tidak diketahui."
            )

        return "\n".join(details)


    def load_skill(self):

        skill_path = (
            Path(__file__).resolve().parent.parent
            / ".opencode"
            / "skills"
            / "token-saver"
            / "SKILL.md"
        )

        if not skill_path.exists():

            print("[WARNING] Token Saver Skill tidak ditemukan.")

            return ""

        return skill_path.read_text(encoding="utf-8")

    # ======================================
    # TIMESTAMP
    # ======================================

    @staticmethod
    def timestamp():

        return int(
            datetime.now(timezone.utc).timestamp() * 1000
        )

    # ======================================
    # SAVE ASSISTANT MESSAGE
    # ======================================

    def save_assistant_message(self, answer: str):

        assistant_message = {
            "id": "msg_" + uuid.uuid4().hex,
            "time": {
                "created": self.timestamp(),
                "completed": self.timestamp()
            },
            "type": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": answer
                }
            ],
            "finish": "stop"
        }

        self.memory.add_message(
            assistant_message,
            self.session_id
        )

    # ======================================
    # EMOTION ENGINE
    # ======================================

    def update_emotion(self, prompt: str):

        text = prompt.lower()

        emotion_rules: list[EmotionRule] = [

            {
                "emotion": "worried",
                "intensity": 0.9,
                "keywords": [
                    "ingin bunuh diri",
                    "menyakiti diri",
                    "tidak aman",
                    "dalam bahaya",
                    "overdosis"
                ]
            },

            {
                "emotion": "angry",
                "intensity": 0.8,
                "keywords": [
                    "sengaja merusak",
                    "aku berjudi lagi",
                    "aku menyakiti orang",
                    "aku tidak peduli aturan"
                ]
            },

            {
                "emotion": "sad",
                "intensity": 0.8,
                "keywords": [
                    "aku sedih",
                    "aku kesepian",
                    "aku menangis",
                    "aku kehilangan",
                    "aku gagal",
                    "aku putus asa"
                ]
            },

            {
                "emotion": "disappointed",
                "intensity": 0.7,
                "keywords": [
                    "aku berbohong",
                    "aku bohong lagi",
                    "aku mengingkari janji",
                    "aku mengulangi kesalahan"
                ]
            },

            {
                "emotion": "proud",
                "intensity": 0.9,
                "keywords": [
                    "aku berhasil",
                    "aku lulus",
                    "aku memenangkan",
                    "aku menyelesaikan proyek",
                    "aku mendapat prestasi"
                ]
            },

            {
                "emotion": "happy",
                "intensity": 0.8,
                "keywords": [
                    "aku senang",
                    "aku bahagia",
                    "ada kabar baik",
                    "aku mendapatkan hadiah",
                    "aku berhasil membuat"
                ]
            },

            {
                "emotion": "joking",
                "intensity": 0.6,
                "keywords": [
                    "haha",
                    "wkwk",
                    "lucu sekali",
                    "aku bercanda"
                ]
            }
        ]

        for rule in emotion_rules:

            if any(
                keyword in text
                for keyword in rule["keywords"]
            ):

                self.emotion = {
                    "current": rule["emotion"],
                    "intensity": rule["intensity"]
                }

                break

        emotion_status = {
            "calm": "santai",
            "worried": "cemas",
            "angry": "marah",
            "sad": "sedih",
            "disappointed": "kecewa",
            "proud": "bangga",
            "happy": "senang",
            "joking": "bercanda"
        }

        status = emotion_status.get(
            self.emotion["current"],
            "netral"
        )

        print(f"[EMOTION] Status: {status}")

    # ======================================
    # DESKTOP AUTOMATION
    # ======================================

    def execute_desktop_command(self, prompt: str):

        try:
            text = prompt.lower().strip()

            explorer_keywords = [
                "explorer",
                "eksplorer",
                "file manager",
                "pengelola file",
                "windows explorer"
            ]

            explorer_actions = [
                "buka",
                "bukakan",
                "jalankan",
                "open",
                "tolong",
                "coba"
            ]

            is_explorer_request = (
                    any(word in text for word in explorer_keywords)
                    and any(word in text for word in explorer_actions)
            )

            result = self.desktop.handle_command(prompt)

            if result is not None:
                print("[DESKTOP] Perintah desktop berhasil diproses.")
                return result

            if is_explorer_request:

                print("[DESKTOP] Menjalankan File Explorer...")

                if self.desktop.open_explorer():
                    return "File Explorer berhasil dibuka."

                return "Maaf, File Explorer gagal dibuka."

            return None

        except Exception as error:

            print(f"[DESKTOP ERROR] {error}")

            return (
                "Maaf, terjadi kesalahan ketika "
                "mengakses aplikasi desktop."
            )

    # ======================================
    # BROWSER AUTOMATION
    # ======================================

    def execute_browser_command(self, prompt: str):

        try:

            result = self.browser.handle_command(prompt)

            if result is None:
                return None

            if result:

                print("[BROWSER] Perintah berhasil dijalankan.")

                return "Perintah browser berhasil dijalankan."

            print("[BROWSER] Perintah gagal dijalankan.")

            return "Maaf, perintah browser gagal dijalankan."

        except Exception as error:

            print(f"[BROWSER ERROR] {error}")

            return (
                "Maaf, terjadi kesalahan ketika "
                "menjalankan browser."
            )

    # ======================================
    # AI ROUTING
    # ======================================

    @staticmethod
    def build_ollama_system_prompt(full_prompt: str) -> str:
        """Pisahkan instruksi sistem dari pesan pengguna."""
        before, marker, remainder = full_prompt.partition("# PESAN PENGGUNA")
        if not marker:
            return full_prompt
        _, instruction_marker, final_instructions = remainder.partition(
            "# INSTRUKSI TERAKHIR"
        )
        if instruction_marker:
            return before + "# INSTRUKSI TERAKHIR" + final_instructions
        return before

    def ask_ollama(self, system_prompt: str, prompt: str, images=None) -> str:
        """Kirim konteks sesi tersimpan dan pesan terbaru ke Ollama."""
        messages = [{"role": "system", "content": system_prompt}]

        # Pesan user terbaru sudah disimpan sebelum fungsi ini dipanggil.
        # Ambil riwayat sebelumnya, lalu normalisasi format lama/baru.
        history = self.memory.get_recent_messages(self.session_id, limit=16)
        for item in history[:-1]:
            role = item.get("type") or item.get("role")
            if role == "user":
                content = item.get("text") or item.get("content") or ""
            elif role == "assistant":
                content = item.get("text") or item.get("content") or ""
                if isinstance(content, list):
                    content = " ".join(
                        str(part.get("text", "")) for part in content
                        if isinstance(part, dict)
                    )
            else:
                continue
            if isinstance(content, str) and content.strip():
                messages.append({"role": role, "content": content.strip()})

        messages.append({"role": "user", "content": prompt})
        # Batas riwayat untuk menjaga penggunaan RAM/VRAM perangkat.
        messages = [messages[0], *messages[-17:]]
        answer = self.ollama.chat(messages, images=images).strip()
        return answer

    def chat(self, prompt: str, images=None):

        profile = self.memory.get_user_profile()
        user_name = str(profile.get("name", "")).strip()
        self.user_name = user_name or "User"

        print("\n========== CARGO IDENTITY ==========")
        print("[AGENT] Profile path:", self.memory.dataset_path)
        print("[AGENT] User name:", repr(self.user_name))
        print("====================================\n")

        prompt = (prompt or "").strip()
        images = images or []

        if images:
            print(f"[AGENT] Menerima {len(images)} gambar.")
            if not prompt:
                prompt = "Tolong jelaskan isi gambar ini."

        if not prompt:
            return ""

        # Reset penanda engine; perintah desktop/browser tidak memakai model
        self.last_engine = "system"

        # Update Emotion
        self.update_emotion(prompt)

        # ==================================
        # SAVE USER MESSAGE
        # ==================================

        user_message = {
            "id": "msg_" + uuid.uuid4().hex,
            "time": {
                "created": self.timestamp()
            },
            "text": prompt,
            "has_image": bool(images),
            "type": "user"
        }

        self.memory.add_message(
            user_message,
            self.session_id
        )

        # ==================================
        # DESKTOP AUTOMATION
        # ==================================

        if not images:

            desktop_answer = self.execute_desktop_command(prompt)

            if desktop_answer is not None:

                self.save_assistant_message(desktop_answer)

                return desktop_answer

        # ==================================
        # BROWSER AUTOMATION
        # ==================================

        if not images:

            browser_answer = self.execute_browser_command(prompt)

            if browser_answer is not None:

                self.save_assistant_message(browser_answer)

                return browser_answer

        # ==================================
        # SYSTEM MONITOR
        # ==================================

        if not images:

            system_answer = self.execute_system_command(prompt)

            if system_answer is not None:
                self.save_assistant_message(system_answer)

                return system_answer

        # ==================================
        # GET MEMORY
        # ==================================

        context = self.memory.get_context()

        context_text = json.dumps(
            context,
            ensure_ascii=False,
            separators=(",", ":")
        )

        emotion_text = json.dumps(
            self.emotion,
            ensure_ascii=False
        )

        # ==================================
        # FULL PROMPT
        # ==================================

        recent = self.memory.get_recent_messages(self.session_id, limit=8)
        recent_summary = []
        for item in recent[:-1]:
            role = item.get("type") or item.get("role") or "unknown"
            content = item.get("text") or item.get("content") or ""
            if isinstance(content, list):
                content = " ".join(
                    str(part.get("text", "")) for part in content
                    if isinstance(part, dict)
                )
            if content:
                recent_summary.append({"role": role, "content": str(content)[:1200]})

        context = self.memory.get_context()
        context_text = json.dumps(context, ensure_ascii=False, separators=(",", ":"))
        history_text = json.dumps(recent_summary, ensure_ascii=False, separators=(",", ":"))
        emotion_text = json.dumps(self.emotion, ensure_ascii=False)

        full_prompt = f"""

IDENTITAS PENGGUNA AKTIF:
- Nama: {self.user_name}
- Utamakan identitas aktif ini jika ada nama berbeda di memori.
- Sebut nama hanya sesekali, jangan di setiap jawaban.

MEMORI JANGKA PANJANG (fakta, preferensi, proyek):
{context_text}

RIWAYAT TERAKHIR SESI INI:
{history_text}

KONDISI EMOSI TERDETEKSI:
{emotion_text}


"""

        # ==================================
        # ROUTE TO THE CORRECT AI ENGINE
        # ==================================

        print("[AI ROUTER] Semua permintaan -> Ollama")
        self.last_engine = "ollama"
        answer = self.ask_ollama(full_prompt, prompt, images=images)

        # ==================================
        # SAVE RESPONSE
        # ==================================

        self.save_assistant_message(answer)

        return answer

    # ======================================
    # REMEMBER
    # ======================================

    def remember(
        self,
        text,
        category="long_term_memory"
    ):

        self.memory.add_memory(
            text,
            category
        )

        return "[MEMORY] Informasi berhasil disimpan."