"""Cross-platform audio capture/playback for CARGO.

Windows: sounddevice + WAV.
Android: MediaRecorder + AAC/M4A (decoded by the server's FFmpeg).
Imports for platform-specific APIs are lazy so importing this module is safe
on either platform.
"""
from __future__ import annotations

import sys
import tempfile
import threading
import wave
from pathlib import Path


def _platform_name() -> str:
    try:
        from kivy.utils import platform
        return platform
    except Exception:
        return "win" if sys.platform.startswith("win") else sys.platform


class AudioManager:
    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        self.sample_rate = int(sample_rate)
        self.channels = int(channels)
        self._stream = None
        self._chunks = []
        self._recording = False
        self._recorder = None
        self._path: str | None = None
        self._lock = threading.Lock()

    def start_recording(self):
        if self._recording:
            return self._path
        if _platform_name() == "android":
            self._start_android()
        else:
            self._start_windows()
        self._recording = True
        return self._path

    def _start_windows(self):
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError(
                "Modul sounddevice belum terpasang. Jalankan: "
                "py -m pip install sounddevice numpy"
            ) from exc

        self._chunks = []
        fd, self._path = tempfile.mkstemp(prefix="cargo_voice_", suffix=".wav")
        import os
        os.close(fd)

        def callback(indata, frames, time_info, status):
            if status:
                # Status perangkat audio tidak selalu fatal; simpan audio yang ada.
                pass
            if self._recording:
                with self._lock:
                    self._chunks.append(indata.copy())

        try:
            self._recording = True
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype="int16",
                callback=callback,
            )
            self._stream.start()
        except Exception as exc:
            self._recording = False
            self._stream = None
            raise RuntimeError(f"Tidak dapat membuka mikrofon Windows: {exc}") from exc

    def _start_android(self):
        try:
            from jnius import autoclass
            from android.permissions import (
                Permission,
                check_permission,
                request_permissions,
            )
        except Exception as exc:
            raise RuntimeError(
                "API mikrofon Android tidak tersedia. Pastikan APK dibangun "
                "dengan Pyjnius dan izin RECORD_AUDIO."
            ) from exc

        try:
            if not check_permission(Permission.RECORD_AUDIO):
                request_permissions([Permission.RECORD_AUDIO])
                raise RuntimeError(
                    "Izin mikrofon diminta. Izinkan akses mikrofon, lalu tekan "
                    "MULAI MEREKAM sekali lagi."
                )

            MediaRecorder = autoclass("android.media.MediaRecorder")
            fd, self._path = tempfile.mkstemp(
                prefix="cargo_voice_", suffix=".m4a"
            )
            import os
            os.close(fd)

            recorder = MediaRecorder()
            recorder.setAudioSource(MediaRecorder.AudioSource.MIC)
            recorder.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
            recorder.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
            # Leave sample rate/channel selection to Android for device compatibility.
            recorder.setOutputFile(self._path)
            recorder.prepare()
            recorder.start()
            self._recorder = recorder
        except RuntimeError:
            raise
        except Exception as exc:
            self._release_android()
            if self._path:
                try:
                    Path(self._path).unlink(missing_ok=True)
                except Exception:
                    pass
            raise RuntimeError(f"Tidak dapat memulai mikrofon Android: {exc}") from exc

    def _release_android(self):
        recorder, self._recorder = self._recorder, None
        if recorder is not None:
            try:
                recorder.reset()
            except Exception:
                pass
            try:
                recorder.release()
            except Exception:
                pass

    def stop_recording(self) -> str:
        if not self._recording and self._recorder is None:
            raise RuntimeError("Perekaman belum dimulai.")

        if self._recorder is not None:
            recorder, self._recorder = self._recorder, None
            try:
                recorder.stop()
            except Exception as exc:
                try:
                    recorder.reset()
                except Exception:
                    pass
                try:
                    recorder.release()
                except Exception:
                    pass
                self._recording = False
                raise RuntimeError(
                    "Rekaman Android terlalu singkat atau gagal disimpan. "
                    "Coba rekam minimal 1–2 detik."
                ) from exc
            finally:
                try:
                    recorder.release()
                except Exception:
                    pass
            self._recording = False
            return self._path

        self._recording = False
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            finally:
                self._stream = None

        try:
            import numpy as np
            with self._lock:
                chunks = list(self._chunks)
            if not chunks:
                raise RuntimeError("Tidak ada audio yang terekam.")
            data = np.concatenate(chunks, axis=0)
            if data.size == 0:
                raise RuntimeError("Audio rekaman kosong.")
            with wave.open(self._path, "wb") as wf:
                wf.setnchannels(self.channels)
                wf.setsampwidth(2)
                wf.setframerate(self.sample_rate)
                wf.writeframes(data.astype("int16", copy=False).tobytes())
        except Exception:
            raise
        return self._path

    @staticmethod
    def play(path: str):
        try:
            from kivy.core.audio import SoundLoader
        except Exception as exc:
            raise RuntimeError("Kivy Audio tidak tersedia pada perangkat ini.") from exc
        sound = SoundLoader.load(path)
        if sound is None:
            raise RuntimeError("Format audio tidak dapat diputar oleh Kivy.")
        sound.play()
        return sound

    def cancel_recording(self):
        """Best-effort cleanup when the user leaves Voice Mode."""
        self._recording = False
        if self._recorder is not None:
            self._release_android()
        if self._stream is not None:
            try:
                self._stream.stop()
            except Exception:
                pass
            try:
                self._stream.close()
            except Exception:
                pass
            self._stream = None
