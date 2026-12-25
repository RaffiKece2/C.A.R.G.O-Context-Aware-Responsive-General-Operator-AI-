
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlparse


class BrowserController:

    def __init__(self):
        self.chrome_path = self.find_chrome()

    @staticmethod
    def find_chrome():

        candidates = [
            Path(os.environ.get("PROGRAMFILES", "C:/Program Files"))
            / "Google/Chrome/Application/chrome.exe",

            Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))
            / "Google/Chrome/Application/chrome.exe",

            Path(os.environ.get("LOCALAPPDATA", ""))
            / "Google/Chrome/Application/chrome.exe",
        ]

        for path in candidates:
            if path.is_file():
                return str(path)

        return None

    def open_chrome(self, url=None):

        if url:
            url = url.strip()

            if url.startswith("www."):
                url = "https://" + url

            elif "://" not in url:
                url = "https://" + url

            parsed = urlparse(url)

            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                print("[BROWSER] URL tidak valid.")
                return False

        try:
            if not self.chrome_path:
                print("[BROWSER] Google Chrome tidak ditemukan.")
                return False

            command = [self.chrome_path]

            if url:
                command.append(url)

            subprocess.Popen(command)

            if url:
                print(f"[BROWSER] Membuka: {url}")
            else:
                print("[BROWSER] Google Chrome berhasil dibuka.")

            return True

        except Exception as error:
            print(f"[BROWSER ERROR] {error}")
            return False

    def handle_command(self, prompt):

        text = prompt.lower().strip()

        # Perintah membuka Chrome tanpa URL
        if re.search(r"\b(buka|jalankan|start)\s+chrome\b", text):
            return self.open_chrome()

        # Perintah membuka website
        url_match = re.search(
            r"https?://[^\s]+|www\.[^\s]+",
            prompt,
            re.IGNORECASE
        )

        if url_match:
            if re.search(
                r"\b(web|link|url)\b",
                text
            ):
                url = url_match.group(0).rstrip(".,!?;)")
                return self.open_chrome(url)

        # Website populer
        websites = {
            "youtube": "https://www.youtube.com",
            "google": "https://www.google.com",
            "github": "https://github.com",
            "facebook": "https://www.facebook.com",
            "instagram": "https://www.instagram.com",
        }

        if re.search(r"\b(web|link|url)\b", text):
            for name, url in websites.items():
                if name in text:
                    return self.open_chrome(url)

        return None
