
import subprocess
from pathlib import Path


class DesktopController:

    def __init__(self):

        self.blender_path = Path(
            r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
        )

        self.vscode_path = Path(
            r"C:\Users\hp\AppData\Local\Programs\Microsoft VS Code\Code.exe"
        )

        self.shutdown_pending = False

        print("[DESKTOP] Desktop Controller berhasil diinisialisasi.")

    # ======================================
    # OPEN APPLICATION
    # ======================================

    def open_application(self, application):

        applications = {
            "blender": self.blender_path,
            "vscode": self.vscode_path
        }

        app_path = applications.get(application)

        if app_path is None:
            return False

        if not app_path.exists():
            print(f"[DESKTOP] Aplikasi tidak ditemukan: {app_path}")
            return False

        try:
            subprocess.Popen([str(app_path)])

            print(f"[DESKTOP] Membuka {application}.")

            return True

        except Exception as error:

            print(f"[DESKTOP ERROR] {error}")

            return False

    # ======================================
    # OPEN FILE EXPLORER
    # ======================================

    def open_explorer(self):

        try:

            subprocess.Popen(["explorer.exe"])

            print("[DESKTOP] File Explorer dibuka.")

            return True

        except Exception as error:

            print(f"[DESKTOP ERROR] {error}")

            return False

    # ======================================
    # SAVE ACTIVE APPLICATION
    # ======================================

    def save(self):

        try:

            import pyautogui

            pyautogui.hotkey("ctrl", "s")

            print("[DESKTOP] Shortcut CTRL + S dikirim.")

            return True

        except Exception as error:

            print(f"[DESKTOP ERROR] {error}")

            return False

    # ======================================
    # SHUTDOWN
    # ======================================

    def shutdown(self):

        self.shutdown_pending = True

        return (
            "Raffi, apakah kamu yakin ingin mematikan komputer? "
            "Ketik 'konfirmasi shutdown' untuk melanjutkan "
            "atau 'batalkan shutdown' untuk membatalkan."
        )

    # ======================================
    # HANDLE COMMAND
    # ======================================

    def handle_command(self, prompt):

        text = prompt.lower().strip()

        # ==================================
        # SHUTDOWN CONFIRMATION
        # ==================================

        if self.shutdown_pending:

            if text in [
                "konfirmasi shutdown",
                "ya shutdown",
                "iya shutdown",
                "konfirmasi",
                "ya matikan komputer"
            ]:

                self.shutdown_pending = False

                try:
                    subprocess.run(
                        ["shutdown", "/s", "/t", "0"],
                        check=True
                    )

                    return "Perintah shutdown berhasil dikirim."

                except Exception as error:
                    return f"Gagal shutdown: {error}"

            if text in [
                "batalkan shutdown",
                "batal",
                "cancel shutdown"
            ]:
                self.shutdown_pending = False
                return "Shutdown dibatalkan."

            return "Konfirmasi shutdown masih menunggu."

        # ==================================
        # OPEN FILE EXPLORER
        # ==================================

        explorer_commands = [
            "explorer",
            "file explorer",
            "buka explorer",
            "buka file explorer",
            "bukakan explorer",
            "bukakan file explorer",
            "jalankan explorer",
            "jalankan file explorer",
            "buka pengelola file",
            "buka folder",
            "buka windows explorer",
            "open explorer",
            "open file explorer"
        ]

        if any(command in text for command in explorer_commands):

            try:

                subprocess.Popen(
                    ["explorer.exe"],
                    shell=False
                )

                print("[DESKTOP] File Explorer berhasil dibuka.")

                return "File Explorer berhasil dibuka."

            except Exception as error:

                print(f"[DESKTOP ERROR] {error}")

                return f"Gagal membuka File Explorer: {error}"

        # ==================================
        # OPEN BLENDER
        # ==================================

        if "blender" in text and any(
                word in text for word in ["buka", "jalankan", "open"]
        ):
            return (
                "Blender berhasil dibuka."
                if self.open_application("blender")
                else "Gagal membuka Blender."
            )

        # ==================================
        # OPEN VSCODE
        # ==================================

        if any(word in text for word in ["vscode", "vs code", "visual studio code"]) and any(
                word in text for word in ["buka", "jalankan", "open"]
        ):
            return (
                "Visual Studio Code berhasil dibuka."
                if self.open_application("vscode")
                else "Gagal membuka Visual Studio Code."
            )

        # ==================================
        # SAVE
        # ==================================

        if text in [
            "save",
            "simpan",
            "save file",
            "simpan file",
            "ctrl s",
            "tekan ctrl s"
        ]:
            return (
                "Ctrl + S berhasil dikirim."
                if self.save()
                else "Gagal mengirim Ctrl + S."
            )

        # ==================================
        # SHUTDOWN
        # ==================================

        if any(command in text for command in [
            "shutdown",
            "matikan komputer",
            "matikan pc",
            "matikan laptop"
        ]):
            return self.shutdown()

        return None
