
import json
from pathlib import Path
from datetime import datetime, timezone
import os
import uuid

from filelock import FileLock


class MemoryMobile:

    def __init__(self):
        root = Path(__file__).resolve().parent.parent
        self.dataset_dir = root / "dataset_mobile"
        self.dataset_dir.mkdir(parents=True, exist_ok=True)

        self.dataset_path = self.dataset_dir / "dataset.json"

        # Kompatibilitas dengan AgentMobile
        self.user_profile_path = self.dataset_path

        self.conversations_path = self.dataset_dir / "conversations.json"

        self.dataset_lock = FileLock(
            str(self.dataset_path) + ".lock",
            timeout=30
        )

        self.conversations_lock = FileLock(
            str(self.conversations_path) + ".lock",
            timeout=30
        )

        # Inisialisasi file jika belum ada
        if not self.dataset_path.exists():
            self.save_json(self.dataset_path, {
                "user_profile": {
                    "name": "Raffi",
                    "preferred_language": "Indonesia"
                },
                "long_term_memory": [],
                "preferences": [],
                "projects": [],
                "important_facts": [],
                "last_updated": None
            })

        if not self.conversations_path.exists():
            self.save_json(self.conversations_path, {
                "sessions": [],
                "active_session": None,
                "total_messages": 0,
                "last_updated": None
            })

        # Pastikan struktur JSON selalu valid
        self.repair_files()

    # =================================
    # BASIC FUNCTIONS
    # =================================

    @staticmethod
    def timestamp():
        return int(datetime.now(timezone.utc).timestamp() * 1000)

    @staticmethod
    def save_json(path, data):

        path = Path(path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temp_path = path.with_name(
            f"{path.stem}.{uuid.uuid4().hex}.tmp"
        )

        try:

            with open(
                    temp_path,
                    "w",
                    encoding="utf-8"
            ) as f:

                json.dump(
                    data,
                    f,
                    indent=4,
                    ensure_ascii=False
                )

                f.flush()
                os.fsync(f.fileno())

            os.replace(temp_path, path)

        finally:

            if temp_path.exists():
                temp_path.unlink()


    @staticmethod
    def load_json(path):
        path = Path(path)

        if not path.exists():
            return {}

        try:
            with open(path, "r", encoding="utf-8-sig") as file:
                content = file.read().strip()

                if not content:
                    return {}

                data = json.loads(content)

                if isinstance(data, dict):
                    return data

                return {}

        except (json.JSONDecodeError, OSError) as error:
            print(f"[MEMORY] Gagal membaca {path.name}: {error}")
            return {}

    def repair_files(self):
        # ==========================================
        # REPAIR DATASET
        # ==========================================

        data = self.load_json(self.dataset_path)

        if not isinstance(data, dict):
            data = {}

        defaults = {
            "user_profile": {
                "name": "Raffi",
                "preferred_language": "Indonesia"
            },
            "long_term_memory": [],
            "preferences": [],
            "projects": [],
            "important_facts": [],
            "last_updated": None
        }

        for key, value in defaults.items():
            if key not in data or not isinstance(data[key], type(value)):
                data[key] = value

        # Pastikan user_profile memiliki struktur yang benar
        data["user_profile"].setdefault("name", "Raffi")
        data["user_profile"].setdefault("preferred_language", "Indonesia")

        self.save_json(self.dataset_path, data)

        # ==========================================
        # REPAIR CONVERSATIONS
        # ==========================================

        conversations = self.load_json(self.conversations_path)

        if not isinstance(conversations, dict):
            conversations = {}

        if not isinstance(conversations.get("sessions"), list):
            conversations["sessions"] = []

        if "active_session" not in conversations:
            conversations["active_session"] = None

        repaired_sessions = []

        for session in conversations["sessions"]:

            if not isinstance(session, dict):
                continue

            # Sinkronisasi ID session
            session_id = (
                    session.get("session_id")
                    or session.get("id")
                    or str(uuid.uuid4())
            )

            session["session_id"] = session_id
            session["id"] = session_id

            # Validasi messages
            if not isinstance(session.get("messages"), list):
                session["messages"] = []

            repaired_sessions.append(session)

        conversations["sessions"] = repaired_sessions

        # Hitung ulang total pesan
        conversations["total_messages"] = sum(
            len(session["messages"])
            for session in repaired_sessions
        )

        conversations.setdefault("last_updated", None)

        self.save_json(self.conversations_path, conversations)

    # =================================
    # LONG-TERM MEMORY
    # =================================

    def get_profile(self):
        data = self.load_json(self.dataset_path)

        if "long_term_memory" not in data:
            data["long_term_memory"] = []

        return data

    def get_user_profile(self):
        """Mengambil profil pengguna untuk AgentMobile."""

        data = self.get_profile()

        profile = data.get("user_profile", {})

        if not isinstance(profile, dict):
            profile = {}

        return profile

    def add_memory(self, text, category="long_term_memory"):
        if not isinstance(text, str) or not text.strip():
            return False

        data = self.get_profile()

        allowed = [
            "long_term_memory",
            "preferences",
            "projects",
            "important_facts"
        ]

        if category not in allowed:
            raise ValueError("Kategori memory tidak valid.")

        if not isinstance(data.get(category), list):
            data[category] = []

        text = text.strip()

        if text not in data[category]:
            data[category].append(text)

        data["last_updated"] = self.timestamp()

        self.save_json(self.dataset_path, data)

        print(f"[MEMORY] Memory tersimpan: {text}")

        return True

    def get_context(self):
        data = self.get_profile()

        return {
            "user_profile": data.get("user_profile", {}),

            "long_term_memory":
                data.get("long_term_memory", [])[-15:],

            "preferences":
                data.get("preferences", [])[-10:],

            "projects":
                data.get("projects", [])[-5:],

            "important_facts":
                data.get("important_facts", [])[-10:]
        }

    # =================================
    # CONVERSATION MEMORY
    # =================================

    def start_session(self, session_id):
        data = self.load_json(self.conversations_path)

        if not isinstance(data.get("sessions"), list):
            data["sessions"] = []

        session = next(
            (item for item in data["sessions"]
             if item.get("session_id", item.get("id")) == session_id),
            None
        )
        if session is None:
            session = {
                "session_id": session_id,
                "id": session_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "messages": []
            }
            data["sessions"].append(session)
        data["active_session"] = session_id
        data["last_updated"] = self.timestamp()

        self.save_json(self.conversations_path, data)

        print(f"C.A.R.G.O Start...")

    def add_message(self, message, session_id):
        data = self.load_json(self.conversations_path)

        if not isinstance(data.get("sessions"), list):
            data["sessions"] = []

        session = next(
            (
                s for s in data["sessions"]
                if s.get("session_id", s.get("id")) == session_id
            ),
            None
        )

        if session is None:
            self.start_session(session_id)
            data = self.load_json(self.conversations_path)

            session = data["sessions"][-1]

        if not isinstance(session.get("messages"), list):
            session["messages"] = []

        session["messages"].append(message)

        # Perbarui session aktif
        data["active_session"] = session_id

        # Hitung total pesan
        data["total_messages"] = sum(
            len(s.get("messages", []))
            for s in data["sessions"]
        )

        data["last_updated"] = self.timestamp()

        self.save_json(self.conversations_path, data)

    def get_messages(self, session_id=None):
        data = self.load_json(self.conversations_path)

        if session_id is None:
            session_id = data.get("active_session")

        session = next(
            (
                s for s in data.get("sessions", [])
                if s.get("session_id", s.get("id")) == session_id
            ),
            None
        )

        return session.get("messages", []) if session else []

    def get_recent_messages(self, session_id=None, limit=10):
        messages = self.get_messages(session_id)

        return messages[-limit:]


# Backward compatibility for older imports.
Memory = MemoryMobile
