"""C.A.R.G.O Mobile - klien Android (Kivy) bertema hijau-hitam.

Tampilannya mengikuti C.A.R.G.O Desktop: intro logo beranimasi, latar
partikel, gelembung chat, indikator berpikir, input gambar, notifikasi
status bar Android, jawaban yang diketik, dan Vision Tech (YOLO + CARGO).
Letakkan icon.png satu folder dengan file ini.
"""
from __future__ import annotations

import base64
from kivy.uix.camera import Camera as KivyCamera
from kivy.graphics import Color, Line, Rectangle, Ellipse, RoundedRectangle, Quad
from kivy.uix.gridlayout import GridLayout
import time
import datetime
import importlib
import json
import math
import mimetypes
import random
import re
import threading
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import requests
from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.core.text.markup import MarkupLabel as CoreMarkupLabel
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp, Metrics
from kivy.properties import (
    BooleanProperty, ListProperty, NumericProperty, StringProperty, ObjectProperty
)
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image as KivyImage
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.label import Label as KivyLabel
from kivy.core.audio import SoundLoader
from kivy.utils import escape_markup, get_color_from_hex, platform

try:
    import cv2  # type: ignore
except Exception:
    cv2 = None

try:
    from ultralytics import YOLO  # type: ignore
except Exception:
    YOLO = None

# ==========================================
# KONFIGURASI
# ==========================================

DEFAULT_PORT = 8001
DEFAULT_API_TOKEN = "C.A.R.G.Obyraffi"
DEFAULT_USER_ID = "USER-001"
REQUEST_TIMEOUT = (8, 300)
DEFAULT_SERVER_URL = "https://commorant-womanishly-aliana.ngrok-free.dev"

BASE_DIR = Path(__file__).resolve().parent
LOGO_FILE = BASE_DIR / "icon.png"
YOLO_MODEL_CANDIDATES = (
    BASE_DIR / "yolo11n.pt",
    BASE_DIR / "yolov8n.pt",
    Path("yolo11n.pt"),
    Path("yolov8n.pt"),
)
IMAGE_EXTS = ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.bmp")
EXTRA_BOTTOM_GAP = dp(16)  # Jarak tambahan agar composer jauh dari nav bar Android


# ==========================================
# WARNA (hijau - hitam)
# ==========================================

def hexc(value: str, alpha: float = 1.0) -> list:
    r, g, b, _ = get_color_from_hex(value)
    return [r, g, b, alpha]


GREEN_RGB = (0.133, 0.886, 0.478)  # #22E27A

C_BG = hexc("#070B09")
C_SURFACE = hexc("#0E1511")
C_SURFACE2 = hexc("#141F19")
C_BORDER = hexc("#1F2F26")
C_GREEN = hexc("#22E27A")
C_GREEN_SOFT = hexc("#8AF0B5")
C_GREEN_DARK = hexc("#0F6B3A")
C_TEXT = hexc("#ECF4EF")
C_MUTED = hexc("#84998D")
C_ERR = hexc("#FF7A7A")
C_WARN = hexc("#E8BE68")
C_USER_BG = hexc("#123524")
C_USER_BORDER = hexc("#1E4D34")

# ==========================================
# UTILITAS
# ==========================================

_logo_tex = None


def logo_texture():
    global _logo_tex

    if _logo_tex is None:
        try:
            _logo_tex = CoreImage(str(LOGO_FILE), mipmap=True).texture
        except Exception:
            _logo_tex = False

    return _logo_tex or None


_glow_tex = None


def glow_texture():
    """Gradien radial putih -> transparan (dipakai untuk semua cahaya)."""

    global _glow_tex

    if _glow_tex is None:
        size = 96
        mid = (size - 1) / 2
        data = bytearray()

        for y in range(size):
            for x in range(size):
                d = math.hypot(x - mid, y - mid) / mid
                a = max(0.0, 1.0 - d) ** 2.2
                data += bytes((255, 255, 255, int(a * 255)))

        texture = Texture.create(size=(size, size), colorfmt="rgba")
        texture.blit_buffer(bytes(data), colorfmt="rgba", bufferfmt="ubyte")
        texture.mag_filter = "linear"
        texture.min_filter = "linear"
        _glow_tex = texture

    return _glow_tex


def normalize_server_url(raw: str) -> str:
    raw = str(raw).strip().rstrip("/")

    if not raw:
        raise ValueError("Alamat server tidak boleh kosong.")

    if not raw.startswith(("http://", "https://")):
        raw = "http://" + raw

    parsed = urlsplit(raw)

    if not parsed.hostname:
        raise ValueError("Alamat server tidak valid.")

    try:
        parsed.port
    except ValueError:
        raise ValueError("Port server tidak valid.")

    return raw


def _format_inline_markup(text: str) -> str:
    """Ubah format **tebal**, *miring*, dan `kode` menjadi Kivy markup yang rapi."""
    tokens: list[str] = []

    def stash(tag: str) -> str:
        idx = len(tokens)
        tokens.append(tag)
        return f"\x00{idx}\x00"

    working = re.sub(
        r"`([^`\n]+)`",
        lambda m: stash(f"[color=#7DFFB0][b]{escape_markup(m.group(1))}[/b][/color]"),
        text,
    )
    working = re.sub(
        r"\*\*(.+?)\*\*|__(.+?)__",
        lambda m: stash(f"[color=#F2FFF7][b]{escape_markup(m.group(1) or m.group(2))}[/b][/color]"),
        working,
    )
    working = re.sub(
        r"(?<!\*)\*(?!\*)([^*\n]+?)(?<!\*)\*(?!\*)|(?<!_)_(?!_)([^_\n]+?)(?<!_)_(?!_)",
        lambda m: stash(f"[color=#B8E8CC][i]{escape_markup(m.group(1) or m.group(2))}[/i][/color]"),
        working,
    )

    escaped = escape_markup(working)
    for idx, tag in enumerate(tokens):
        escaped = escaped.replace(f"\x00{idx}\x00", tag)
    return escaped


def format_cargo_response(raw_text: str, error: bool = False) -> str:
    """Rapikan respons CARGO agar tanda * berubah menjadi list & gaya yang nyaman dibaca."""
    if error:
        return escape_markup(raw_text)

    lines = raw_text.replace("\r\n", "\n").split("\n")
    formatted_lines: list[str] = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            formatted_lines.append("")
            continue

        if re.match(r"^[-*]{3,}$", stripped):
            formatted_lines.append("[color=#1F4A32]────────────────────[/color]")
            continue

        m_head = re.match(r"^#{1,3}\s+(.+)$", stripped)
        if m_head:
            formatted_lines.append(
                f"[color=#7DFFB0][b]{_format_inline_markup(m_head.group(1))}[/b][/color]"
            )
            continue

        m_bullet = re.match(r"^([*•\-])\s+(.+)$", stripped)
        if m_bullet:
            leading_ws = line[:len(line) - len(line.lstrip(" \t"))]
            indent_level = len(leading_ws.replace("\t", "    ")) // 2
            pad = "  " * indent_level
            bullet_glyph = "◦" if indent_level > 0 else "•"
            body_html = _format_inline_markup(m_bullet.group(2))
            formatted_lines.append(
                f"{pad}[color=#22E27A][b]{bullet_glyph}[/b][/color] {body_html}"
            )
            continue

        m_num = re.match(r"^(\d+)[.)]\s+(.+)$", stripped)
        if m_num:
            num_str, item_text = m_num.group(1), m_num.group(2)
            formatted_lines.append(
                f"[color=#22E27A][b]{num_str}.[/b][/color] {_format_inline_markup(item_text)}"
            )
            continue

        formatted_lines.append(_format_inline_markup(line))

    return "\n".join(formatted_lines)


def shorten_scan_note(text: str, max_chars: int = 150) -> tuple:
    """Ringkas jawaban scan menjadi (judul, maksimal dua kalimat)."""
    text = re.sub(r"[*`#]+", "", text or "")
    lines = [
        re.sub(r"^\s*(?:[-•]\s+|(?:nama(?: objek)?|objek|fungsi)\s*:\s*)", "", line, flags=re.I).strip()
        for line in text.splitlines()
    ]
    lines = [line for line in lines if line]

    title = ""
    if len(lines) > 1 and len(lines[0]) <= 32:
        title = lines.pop(0).rstrip(" .:,")

    sentences = re.split(r"(?<=[.!?])\s+", " ".join(lines))
    # lewati sapaan pendek seperti "Tentu!" di awal jawaban
    while len(sentences) > 1 and len(sentences[0]) < 16:
        sentences.pop(0)
    body = sentences[0]
    if len(sentences) > 1 and len(body) + len(sentences[1]) < max_chars:
        body = f"{body} {sentences[1]}"

    if len(body) > max_chars:
        # potong di batas kata, bukan di tengah kata
        body = body[:max_chars + 1].rsplit(" ", 1)[0][:max_chars].rstrip(" ,;:-") + "…"

    return title, body


def measure_text(text: str, font_size, bold: bool = False) -> tuple:
    """Ukuran alami teks (tanpa pembungkusan)."""

    core = CoreLabel(text=text, font_size=font_size, bold=bold)
    core.refresh()

    return core.texture.size if core.texture else (0, 0)


def responsive(value: float, min_scale: float = 0.84, max_scale: float = 1.0):
    """Ukuran dp yang menyesuaikan lebar layar, tanpa mengubah tema UI."""
    width_dp = Window.width / max(dp(1), 1)
    scale = max(min_scale, min(max_scale, width_dp / 400.0))
    return dp(value * scale)


def stop_animations(widget):
    """Hentikan semua timer animasi di dalam widget yang akan dibuang."""

    for child in widget.walk(restrict=True):
        stop = getattr(child, "stop", None)

        if callable(stop) and child is not widget:
            stop()


def encode_image_file(path: str) -> dict:
    """Baca file gambar menjadi dictionary siap kirim ke server."""
    file_path = Path(path)
    raw = file_path.read_bytes()
    mime, _ = mimetypes.guess_type(str(file_path))
    if not mime or not mime.startswith("image/"):
        mime = "image/jpeg"
    return {
        "path": str(file_path),
        "name": file_path.name,
        "mime": mime,
        "b64": base64.b64encode(raw).decode("ascii"),
    }


def greeting_by_hour(name: str = "") -> tuple[str, str]:
    """Buat judul dan pesan sapaan sesuai jam saat ini."""
    hour = datetime.datetime.now().hour
    target = name.strip() or "Pengguna"
    if 4 <= hour < 11:
        salam = "Selamat pagi"
    elif 11 <= hour < 15:
        salam = "Selamat siang"
    elif 15 <= hour < 18:
        salam = "Selamat sore"
    else:
        salam = "Selamat malam"
    return (
        "C.A.R.G.O",
        f"{salam}, {target}! Ada yang bisa saya bantu hari ini?",
    )


def _android_start_image_picker(callback):
    """Buka galeri / pemilih gambar bawaan Android via Intent."""
    try:
        android_activity = importlib.import_module("android.activity")
        jnius = importlib.import_module("jnius")
        autoclass = jnius.autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        REQUEST_CODE = 9042

        def on_activity_result(request_code, result_code, intent):
            if request_code != REQUEST_CODE:
                return
            try:
                android_activity.unbind(on_activity_result=on_activity_result)
            except Exception:
                pass

            if result_code != -1 or intent is None:
                return

            uri = intent.getData()
            if uri is None:
                return

            try:
                current = PythonActivity.mActivity
                resolver = current.getContentResolver()
                stream = resolver.openInputStream(uri)
                if stream is None:
                    return

                data = bytearray()
                buf = bytearray(8192)
                while True:
                    read_len = stream.read(buf)
                    if read_len <= 0:
                        break
                    data.extend(buf[:read_len])
                stream.close()

                mime = str(resolver.getType(uri) or "image/jpeg")
                ext = mimetypes.guess_extension(mime) or ".jpg"
                cache_dir = Path(App.get_running_app().user_data_dir) / "picked_images"
                cache_dir.mkdir(parents=True, exist_ok=True)
                dest = cache_dir / f"cargo_img_{random.randint(10000, 99999)}{ext}"
                dest.write_bytes(bytes(data))

                Clock.schedule_once(lambda *_: callback(str(dest)), 0)
            except Exception as exc:
                Clock.schedule_once(
                    lambda *_: App.get_running_app().toast(
                        f"Gagal membaca gambar: {exc}", error=True
                    ),
                    0,
                )

        android_activity.bind(on_activity_result=on_activity_result)
        intent = Intent(Intent.ACTION_GET_CONTENT)
        intent.setType("image/*")
        intent.addCategory(Intent.CATEGORY_OPENABLE)
        chooser = Intent.createChooser(intent, "Pilih Gambar")
        PythonActivity.mActivity.startActivityForResult(chooser, REQUEST_CODE)
        return True
    except Exception:
        return False


def push_android_notification(title: str, message: str, notif_id: int = 1001) -> bool:
    """Kirim notifikasi ke status bar Android bila berjalan di perangkat Android."""
    if platform != "android":
        return False

    try:
        autoclass = importlib.import_module("jnius").autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        NotificationManager = autoclass("android.app.NotificationManager")
        NotificationChannel = autoclass("android.app.NotificationChannel")
        NotificationBuilder = autoclass("android.app.Notification$Builder")
        BuildVersion = autoclass("android.os.Build$VERSION")

        activity = PythonActivity.mActivity
        service = activity.getSystemService(Context.NOTIFICATION_SERVICE)
        channel_id = "cargo_updates_channel"

        if BuildVersion.SDK_INT >= 26:
            channel = NotificationChannel(
                channel_id,
                "Kabar C.A.R.G.O",
                NotificationManager.IMPORTANCE_DEFAULT,
            )
            service.createNotificationChannel(channel)

        app_info = activity.getApplicationInfo()
        icon_id = app_info.icon

        if BuildVersion.SDK_INT >= 26:
            builder = NotificationBuilder(activity, channel_id)
        else:
            builder = NotificationBuilder(activity)

        builder.setContentTitle(title)
        builder.setContentText(message)
        builder.setSmallIcon(icon_id)
        builder.setAutoCancel(True)

        service.notify(notif_id, builder.build())
        return True
    except Exception:
        return False


# ==========================================
# WIDGET DASAR
# ==========================================

class Panel(BoxLayout):
    """BoxLayout dengan latar membulat + garis tepi (bisa dianimasikan)."""

    bg = ListProperty([0, 0, 0, 0])
    border = ListProperty([0, 0, 0, 0])
    radius = NumericProperty(dp(14))
    border_w = NumericProperty(dp(1))

    def __init__(self,radius=dp(14), **kwargs):
        # corners: [kiri-atas, kanan-atas, kanan-bawah, kiri-bawah]
        self.corners = kwargs.pop("corners", None)
        super().__init__(**kwargs)

        with self.canvas.before:
            self._bg_color = Color(*self.bg)
            self._bg_rect = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[self.radius]
            )
            self._bd_color = Color(*self.border)
            self._bd_line = Line(
                rounded_rectangle=(
                    self.x, self.y, self.width, self.height, self.radius
                ),
                width=self.border_w
            )

        self.bind(
            pos=self._sync, size=self._sync, bg=self._sync,
            border=self._sync, radius=self._sync, border_w=self._sync
        )

    def _sync(self, *_):
        self._bg_color.rgba = self.bg
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        radii = self.corners or [self.radius] * 4
        self._bg_rect.radius = list(radii)

        self._bd_color.rgba = self.border
        self._bd_line.rounded_rectangle = (
            self.x, self.y, self.width, self.height, *radii
        )
        self._bd_line.width = self.border_w


class AnimatedLogo(Widget):
    """Logo CARGO: glow berdenyut, cincin orbit berputar, efek melayang."""

    scale = NumericProperty(1.0)
    alpha = NumericProperty(1.0)
    active = BooleanProperty(False)

    def __init__(
            self,
            logo_size=dp(40),
            pad=dp(10),
            orbit=False,
            bob=False,
            glow=1.0,
            always=True,
            fps=30,
            **kwargs
    ):
        super().__init__(size_hint=(None, None), **kwargs)

        self.logo_size = logo_size
        self.pad = pad
        self.orbit = orbit
        self.bob = bob
        self.glow = glow
        self.always = always
        self.fps = fps

        self.size = (logo_size + pad * 2, logo_size + pad * 2)

        self._t = 0.0
        self._phase = random.random() * 6.28
        self._event = None

        texture = logo_texture()

        with self.canvas:
            self._glow_c = Color(*GREEN_RGB, 0)
            self._glow = Rectangle(texture=glow_texture())

            self._arcs = []
            for _ in range(2):
                segments = []
                for _ in range(4):
                    color = Color(*GREEN_RGB, 0)
                    line = Line(
                        circle=(0, 0, 1, 0, 10), width=dp(1.6),
                        cap="round"
                    )
                    segments.append((color, line))
                self._arcs.append(segments)

            self._img_color = Color(1, 1, 1, 1)

            if texture is not None:
                self._img = Rectangle(texture=texture)
            else:
                self._img = RoundedRectangle(radius=[dp(10)])

        self.bind(
            pos=lambda *_: self._draw(),
            size=lambda *_: self._draw(),
            scale=lambda *_: self._draw(),
            alpha=lambda *_: self._draw()
        )

        self._draw()

        if always:
            self._start()

    def _start(self):
        if self._event is None:
            self._event = Clock.schedule_interval(
                self._tick, 1.0 / self.fps
            )

    def _stop(self):
        if self._event is not None:
            self._event.cancel()
            self._event = None

    def stop(self):
        self.always = False
        self._stop()

    def on_parent(self, _widget, parent):
        if parent is None:
            self._stop()
        elif self.always or self.active:
            self._start()

    def set_active(self, active: bool):
        self.active = active

        if active:
            self._start()
        elif not self.always:
            self._stop()

        self._draw()

    def _tick(self, dt):
        self._t += dt
        self._draw()

    def _draw(self):
        t = self._t + self._phase
        pulse = 0.5 + 0.5 * math.sin(t * 2.0)
        boost = 2.6 if self.active else 1.0

        cx = self.center_x
        cy = self.center_y

        if self.bob:
            cy += math.sin(t * 1.5) * dp(3)

        r = (self.logo_size * 0.5 + self.pad * 0.95) * 1.25

        a = (0.30 + 0.30 * pulse) * self.glow * self.alpha
        a *= 1.6 if self.active else 1.0

        self._glow_c.a = min(max(a, 0.0), 0.95)
        self._glow.pos = (cx - r, cy - r)
        self._glow.size = (2 * r, 2 * r)

        show_rings = self.orbit or self.active

        radii = (
            self.logo_size * 0.5 + self.pad * 0.5,
            self.logo_size * 0.5 + self.pad * 0.8
        )
        speeds = (-110 * boost, 70 * boost)

        for ring, segments in enumerate(self._arcs):
            head = (t * speeds[ring]) % 360
            direction = 1 if speeds[ring] > 0 else -1

            for k, (color, line) in enumerate(segments):
                if not show_rings:
                    color.a = 0
                    continue

                seg = 20
                a0 = head - direction * (k + 1) * seg
                a1 = a0 + direction * seg

                line.circle = (
                    cx, cy, radii[ring], min(a0, a1), max(a0, a1)
                )

                fade = 0.95 - k * 0.24
                color.a = max(0.0, fade * self.alpha * (1 if ring == 0 else 0.55))

        size = self.logo_size * self.scale * (1 + 0.025 * pulse)

        self._img_color.a = self.alpha
        self._img.size = (size, size)
        self._img.pos = (cx - size / 2, cy - size / 2)


class PulseDot(Widget):
    """Titik status dengan gelombang berdenyut."""

    def __init__(self, color=None, pulse=False, **kwargs):
        super().__init__(size_hint=(None, None), size=(dp(20), dp(20)), **kwargs)

        self._color = list(color or C_WARN)
        self._pulse = pulse
        self._t = 0.0
        self._event = None

        with self.canvas:
            self._ring_c = Color(*self._color[:3], 0)
            self._ring = Line(circle=(0, 0, 1), width=dp(1.3))
            self._core_c = Color(*self._color)
            self._core = Ellipse()

        self.bind(pos=lambda *_: self._draw(), size=lambda *_: self._draw())
        self.set_state(self._color, pulse)

    def set_state(self, color, pulse):
        self._color = list(color)
        self._pulse = pulse

        if pulse and self._event is None:
            self._event = Clock.schedule_interval(self._tick, 1 / 24)
        elif not pulse and self._event is not None:
            self._event.cancel()
            self._event = None

        self._draw()

    def on_parent(self, _widget, parent):
        if parent is None and self._event is not None:
            self._event.cancel()
            self._event = None

    def _tick(self, dt):
        self._t += dt
        self._draw()

    def _draw(self):
        cx, cy = self.center
        r = dp(3.6)

        self._core_c.rgba = self._color
        self._core.pos = (cx - r, cy - r)
        self._core.size = (2 * r, 2 * r)

        if self._pulse:
            phase = (self._t * 0.9) % 1.0
            rr = dp(3.5) + phase * dp(6.5)

            self._ring_c.rgba = [*self._color[:3], (1 - phase) * 0.7]
            self._ring.circle = (cx, cy, rr)
        else:
            self._ring_c.a = 0


class ThinkingDots(Widget):
    """Tiga titik melompat."""

    def __init__(self, **kwargs):
        super().__init__(
            size_hint=(None, None), size=(dp(46), dp(26)), **kwargs
        )

        self._t = 0.0
        self._event = None
        self._dots = []

        with self.canvas:
            for _ in range(3):
                color = Color(*GREEN_RGB, 1)
                self._dots.append((color, Ellipse()))

        self.bind(pos=lambda *_: self._draw(), size=lambda *_: self._draw())
        self._draw()

    def on_parent(self, _widget, parent):
        if parent is None:
            if self._event is not None:
                self._event.cancel()
                self._event = None
        elif self._event is None:
            self._event = Clock.schedule_interval(self._tick, 1 / 30)

    def _tick(self, dt):
        self._t += dt
        self._draw()

    def _draw(self):
        for i, (color, ellipse) in enumerate(self._dots):
            lift = max(0.0, math.sin(self._t * 6.0 - i * 0.9))
            r = dp(3.0) + lift * dp(1.2)

            x = self.x + dp(8) + i * dp(14)
            y = self.center_y + lift * dp(4)

            color.a = 0.35 + 0.65 * lift
            ellipse.pos = (x - r, y - r)
            ellipse.size = (2 * r, 2 * r)


class ParticleLayer(Widget):
    """Latar: cahaya hijau melayang + titik-titik yang naik pelan."""

    def __init__(self, count=18, alpha=0.5, blobs=True, **kwargs):
        super().__init__(**kwargs)

        self.alpha = alpha
        self._t = 0.0
        self._ready = False

        self._blobs = []
        self._dots = []

        with self.canvas:
            if blobs:
                for fx, fy, radius, strength, phase in (
                        (0.85, 0.88, dp(260), 0.018, 0.0),
                        (0.10, 0.10, dp(240), 0.012, 2.1),
                ):
                    self._blobs.append((
                        Color(*GREEN_RGB, 0),
                        Rectangle(texture=glow_texture()),
                        fx, fy, radius * 1.5, strength, phase
                    ))

            for _ in range(count):
                color = Color(*GREEN_RGB, 0)
                ellipse = Ellipse()
                self._dots.append({
                    "c": color, "e": ellipse,
                    "x": 0, "y": 0,
                    "r": random.uniform(dp(1.0), dp(2.4)),
                    "v": random.uniform(dp(5), dp(18)),
                    "ph": random.uniform(0, 6.28),
                    "a": random.uniform(0.35, 0.95)
                })

        self.bind(size=self._on_size, pos=self._on_size)
        self._event = Clock.schedule_interval(self._tick, 1 / 24)

    def stop(self):
        if self._event is not None:
            self._event.cancel()
            self._event = None

    def on_parent(self, _widget, parent):
        if parent is None:
            self.stop()

    def _on_size(self, *_):
        if self.width <= 1 or self.height <= 1:
            return

        if not self._ready:
            self._ready = True

            for d in self._dots:
                d["x"] = self.x + random.uniform(0, self.width)
                d["y"] = self.y + random.uniform(0, self.height)

        self._draw()

    def _tick(self, dt):
        if not self._ready or not self.get_root_window():
            return

        self._t += dt

        for d in self._dots:
            d["y"] += d["v"] * dt
            d["x"] += math.sin(self._t * 0.6 + d["ph"]) * dp(6) * dt

            if d["y"] > self.top + dp(10):
                d["y"] = self.y - dp(10)
                d["x"] = self.x + random.uniform(0, self.width)

        self._draw()

    def _draw(self):
        for color, rect, fx, fy, radius, strength, phase in self._blobs:
            cx = self.x + self.width * (fx + 0.05 * math.sin(self._t * 0.25 + phase))
            cy = self.y + self.height * (fy + 0.05 * math.cos(self._t * 0.21 + phase))

            color.a = min(0.5, strength * self.alpha * 9)
            rect.pos = (cx - radius, cy - radius)
            rect.size = (2 * radius, 2 * radius)

        for d in self._dots:
            d["c"].a = d["a"] * 0.5 * self.alpha
            d["e"].pos = (d["x"] - d["r"], d["y"] - d["r"])
            d["e"].size = (2 * d["r"], 2 * d["r"])


class IconButton(ButtonBehavior, Widget):
    """Tombol ikon yang digambar sendiri (tanpa glyph font)."""

    def __init__(self, kind="dots", **kwargs):
        super().__init__(
            size_hint=(None, None), size=(dp(44), dp(44)), **kwargs
        )

        self.kind = kind

        with self.canvas:
            self._bg_c = Color(*GREEN_RGB, 0)
            self._bg = RoundedRectangle(radius=[dp(12)])
            self._fg_c = Color(*C_MUTED)
            self._items = []

            if kind == "dots":
                for _ in range(3):
                    self._items.append(Ellipse())

        self.bind(
            pos=lambda *_: self._draw(), size=lambda *_: self._draw(),
            state=lambda *_: self._on_state()
        )
        self._draw()

    def _on_state(self):
        down = self.state == "down"
        self._bg_c.a = 0.18 if down else 0
        self._fg_c.rgba = C_TEXT if down else C_MUTED

    def _draw(self):
        self._bg.pos = self.pos
        self._bg.size = self.size

        cx, cy = self.center

        if self.kind == "dots":
            r = dp(2.3)

            for i, dot in enumerate(self._items):
                y = cy + (1 - i) * dp(7)
                dot.pos = (cx - r, y - r)
                dot.size = (2 * r, 2 * r)


class AttachImageButton(ButtonBehavior, Widget):
    """Tombol bulat untuk memilih gambar (ikon galeri/gunung digambar manual)."""

    active = BooleanProperty(False)

    def __init__(self, **kwargs):
        button_size = kwargs.pop("button_size", dp(40))
        super().__init__(
            size_hint=(None, None), size=(button_size, button_size), **kwargs
        )

        with self.canvas:
            self._bg_c = Color(*C_SURFACE2)
            self._bg = Ellipse()
            self._bd_c = Color(*C_BORDER)
            self._bd = Line(circle=(0, 0, 1), width=dp(1.1))
            self._fg_c = Color(*C_GREEN_SOFT)
            self._frame = Line(
                rounded_rectangle=(0, 0, 10, 10, dp(3)), width=dp(1.5)
            )
            self._mountain = Line(
                points=[0, 0, 0, 0, 0, 0], width=dp(1.4),
                cap="round", joint="round"
            )
            self._sun = Ellipse()

        self.bind(
            pos=lambda *_: self._draw(),
            size=lambda *_: self._draw(),
            state=lambda *_: self._update_colors(),
            active=lambda *_: self._update_colors(),
        )
        self._update_colors()
        self._draw()

    def _update_colors(self):
        down = self.state == "down"
        if down:
            self._bg_c.rgba = hexc("#22E27A", 0.25)
            self._bd_c.rgba = C_GREEN
            self._fg_c.rgba = C_GREEN_SOFT
        elif self.active:
            self._bg_c.rgba = hexc("#143B24")
            self._bd_c.rgba = C_GREEN
            self._fg_c.rgba = C_GREEN
        else:
            self._bg_c.rgba = C_SURFACE2
            self._bd_c.rgba = C_BORDER
            self._fg_c.rgba = hexc("#A9C4B5")

    def _draw(self):
        cx, cy = self.center
        r = self.width / 2

        self._bg.pos = (cx - r, cy - r)
        self._bg.size = (2 * r, 2 * r)
        self._bd.circle = (cx, cy, r - dp(0.6))

        fw = dp(17)
        fh = dp(14)
        fx = cx - fw / 2
        fy = cy - fh / 2
        self._frame.rounded_rectangle = (fx, fy, fw, fh, dp(3))

        self._mountain.points = [
            fx + dp(2.5), fy + dp(3),
            fx + dp(7), fy + dp(8),
            fx + dp(10.5), fy + dp(4.8),
            fx + dp(13.5), fy + dp(7.2),
            fx + dp(15), fy + dp(3),
        ]

        sr = dp(1.7)
        self._sun.pos = (fx + dp(11.5) - sr, fy + dp(10.2) - sr)
        self._sun.size = (2 * sr, 2 * sr)


class VisionCameraButton(ButtonBehavior, Widget):
    """Tombol bulat untuk membuka mode Vision Tech."""

    active = BooleanProperty(False)

    def __init__(self, **kwargs):
        button_size = kwargs.pop("button_size", dp(40))
        super().__init__(
            size_hint=(None, None), size=(button_size, button_size), **kwargs
        )

        with self.canvas:
            self._bg_c = Color(*C_SURFACE2)
            self._bg = Ellipse()
            self._bd_c = Color(*C_BORDER)
            self._bd = Line(circle=(0, 0, 1), width=dp(1.1))
            self._fg_c = Color(*C_GREEN_SOFT)
            self._eye_outer = Line(ellipse=(0, 0, 10, 6), width=dp(1.4))
            self._pupil = Ellipse()

        self.bind(
            pos=lambda *_: self._draw(),
            size=lambda *_: self._draw(),
            state=lambda *_: self._update_colors(),
            active=lambda *_: self._update_colors(),
        )
        self._update_colors()
        self._draw()

    def _update_colors(self):
        down = self.state == "down"
        if down or self.active:
            self._bg_c.rgba = hexc("#16442A")
            self._bd_c.rgba = C_GREEN
            self._fg_c.rgba = C_GREEN_SOFT
        else:
            self._bg_c.rgba = C_SURFACE2
            self._bd_c.rgba = C_BORDER
            self._fg_c.rgba = hexc("#A9C4B5")

    def _draw(self):
        cx, cy = self.center
        r = self.width / 2

        self._bg.pos = (cx - r, cy - r)
        self._bg.size = (2 * r, 2 * r)
        self._bd.circle = (cx, cy, r - dp(0.6))

        ew = dp(17)
        eh = dp(10)
        self._eye_outer.ellipse = (cx - ew / 2, cy - eh / 2, ew, eh)

        pr = dp(2.4)
        self._pupil.pos = (cx - pr, cy - pr)
        self._pupil.size = (2 * pr, 2 * pr)


class CloseBadgeButton(ButtonBehavior, Widget):
    """Tombol bulat silang (×) kecil untuk menghapus gambar terpilih."""

    def __init__(self, **kwargs):
        super().__init__(
            size_hint=(None, None), size=(dp(24), dp(24)), **kwargs
        )
        with self.canvas:
            self._bg_c = Color(*hexc("#261212", 0.92))
            self._bg = Ellipse()
            self._bd_c = Color(*C_ERR, 0.7)
            self._bd = Line(circle=(0, 0, 1), width=dp(1))
            self._x_c = Color(*C_ERR)
            self._l1 = Line(points=[0, 0, 0, 0], width=dp(1.6), cap="round")
            self._l2 = Line(points=[0, 0, 0, 0], width=dp(1.6), cap="round")

        self.bind(
            pos=lambda *_: self._draw(),
            size=lambda *_: self._draw(),
            state=lambda *_: self._on_state(),
        )
        self._draw()

    def _on_state(self):
        self._bg_c.rgba = hexc("#4A1919") if self.state == "down" else hexc("#261212", 0.92)

    def _draw(self):
        cx, cy = self.center
        r = self.width / 2
        self._bg.pos = (cx - r, cy - r)
        self._bg.size = (2 * r, 2 * r)
        self._bd.circle = (cx, cy, r - dp(0.5))

        d = dp(4.5)
        self._l1.points = [cx - d, cy - d, cx + d, cy + d]
        self._l2.points = [cx - d, cy + d, cx + d, cy - d]


class SendButton(ButtonBehavior, Widget):
    """Tombol kirim bulat dengan panah; menyala hijau saat ada teks/gambar."""

    ready = BooleanProperty(False)

    def __init__(self, **kwargs):
        button_size = kwargs.pop("button_size", dp(42))
        super().__init__(
            size_hint=(None, None), size=(button_size, button_size), **kwargs
        )

        with self.canvas:
            self._glow_c = Color(*GREEN_RGB, 0)
            self._glow = Rectangle(texture=glow_texture())
            self._bg_c = Color(*hexc("#14241B"))
            self._bg = Ellipse()
            self._fg_c = Color(*hexc("#4A6556"))
            self._arrow = Line(points=[0, 0, 0, 0], width=dp(2),
                               cap="round", joint="round")
            self._head = Line(points=[0, 0, 0, 0, 0, 0], width=dp(2),
                              cap="round", joint="round")

        self.bind(
            pos=lambda *_: self._draw(), size=lambda *_: self._draw(),
            ready=lambda *_: self._on_ready()
        )
        self._draw()

    def _on_ready(self):
        if self.ready:
            self._bg_c.rgba = hexc("#2BE882")
            self._fg_c.rgba = hexc("#03140B")
            self._glow_c.a = 0.28
        else:
            self._glow_c.a = 0
            self._bg_c.rgba = hexc("#14241B")
            self._fg_c.rgba = hexc("#4A6556")

    def _draw(self):
        cx, cy = self.center
        r = self.width / 2
        g = r * 2.2

        self._glow.pos = (cx - g, cy - g)
        self._glow.size = (2 * g, 2 * g)

        self._bg.pos = (cx - r, cy - r)
        self._bg.size = (2 * r, 2 * r)

        h = dp(8)
        w = dp(6)

        self._arrow.points = [cx, cy - h, cx, cy + h]
        self._head.points = [cx - w, cy + h - w, cx, cy + h, cx + w, cy + h - w]


class MenuItem(ButtonBehavior, Label):
    def __init__(self, **kwargs):
        super().__init__(
            size_hint_y=None, height=dp(48), halign="left", valign="middle",
            color=C_TEXT, font_size=sp(15), **kwargs
        )
        self.bind(size=lambda *_: setattr(self, "text_size", (self.width - dp(24), self.height)))

        with self.canvas.before:
            self._c = Color(*GREEN_RGB, 0)
            self._r = RoundedRectangle(radius=[dp(10)])

        self.bind(pos=self._sync, size=self._sync, state=self._state)

    def _sync(self, *_):
        self._r.pos = self.pos
        self._r.size = self.size

    def _state(self, *_):
        self._c.a = 0.18 if self.state == "down" else 0


class Chip(ButtonBehavior, Panel):
    """Saran cepat di tampilan awal (kartu dengan panah)."""

    def __init__(self, text, callback, **kwargs):
        super().__init__(
            size_hint_y=None, height=dp(50), radius=dp(14),
            bg=C_SURFACE, border=C_BORDER,
            padding=[dp(16), 0, dp(10), 0], spacing=dp(8), **kwargs
        )

        self.text = text
        self.callback = callback

        label = Label(
            text=text, color=C_TEXT, font_size=sp(13.5),
            halign="left", valign="middle"
        )
        label.bind(size=lambda w, s: setattr(w, "text_size", s))
        arrow = Label(
            text="›", color=C_GREEN, font_size=sp(22),
            size_hint_x=None, width=dp(18)
        )
        self.add_widget(label)
        self.add_widget(arrow)

        self.bind(state=self._state)
        self.bind(on_release=lambda *_: self.callback(self.text))

    def _state(self, *_):
        down = self.state == "down"
        self.bg = C_SURFACE2 if down else C_SURFACE
        self.border = C_GREEN if down else C_BORDER


class TextButton(ButtonBehavior, Panel):
    """Tombol teks kecil (Salin / Ulang / Simpan / Batal)."""

    def __init__(self, text, primary=False, **kwargs):
        self.primary = primary

        super().__init__(
            size_hint=kwargs.pop("size_hint", (None, None)),
            size=kwargs.pop("size", (dp(64), dp(32))),
            radius=kwargs.pop("radius", dp(10)),
            bg=C_GREEN if primary else C_SURFACE,
            border=[0, 0, 0, 0] if primary else C_BORDER,
            **kwargs
        )

        self.label = Label(
            text=text, font_size=sp(12.5), bold=primary,
            color=hexc("#03140B") if primary else C_TEXT
        )
        self.add_widget(self.label)
        self.bind(state=self._state)

    def _state(self, *_):
        if self.primary:
            self.bg = C_GREEN_SOFT if self.state == "down" else C_GREEN
        else:
            self.bg = C_SURFACE2 if self.state == "down" else C_SURFACE


class GlowBar(Widget):
    """Loading bar dengan ujung bercahaya."""

    value = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        with self.canvas:
            Color(1, 1, 1, 0.08)
            self._track = RoundedRectangle(radius=[dp(2)])
            self._glow_c = Color(*GREEN_RGB, 0)
            self._glow = Ellipse()
            self._fill_c = Color(*C_GREEN)
            self._fill = RoundedRectangle(radius=[dp(2)])

        self.bind(pos=lambda *_: self._draw(), size=lambda *_: self._draw(),
                  value=lambda *_: self._draw())

    def _draw(self):
        self._track.pos = self.pos
        self._track.size = self.size

        w = max(0.0, self.width * self.value)
        self._fill.pos = self.pos
        self._fill.size = (w, self.height)

        r = dp(9)
        hx = self.x + w
        hy = self.center_y

        self._glow_c.a = 0.4 if w > 0 else 0
        self._glow.pos = (hx - r, hy - r)
        self._glow.size = (2 * r, 2 * r)


# ==========================================
# VISION TECH (YOLO TRACKING + CARGO SCAN)
# ==========================================

def _download_yolo_from_server(server_url: str, api_token: str, dest_path: Path) -> bool:
    """Unduh file model YOLO dari server ke cache lokal aplikasi."""
    if not server_url or not api_token:
        return False
    try:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest_path.with_suffix(".part")
        with requests.get(
                server_url.rstrip("/") + "/vision/model",
                headers={"X-API-Key": api_token},
                stream=True,
                timeout=(10, 180),
        ) as resp:
            resp.raise_for_status()
            with tmp_path.open("wb") as f:
                for chunk in resp.iter_content(chunk_size=65536):
                    if chunk:
                        f.write(chunk)
        tmp_path.replace(dest_path)
        return dest_path.exists() and dest_path.stat().st_size > 0
    except Exception:
        return False


def _load_yolo_model(app_ref=None, on_status=None):
    """Muat model YOLO dari cache lokal; bila belum ada, unduh dari server."""
    if YOLO is None:
        return None

    cache_path = (
        Path(app_ref.user_data_dir) / "models" / "yolo_remote.pt"
        if app_ref is not None
        else BASE_DIR / "yolo11n.pt"
    )

    if not cache_path.exists() and app_ref is not None:
        if callable(on_status):
            Clock.schedule_once(
                lambda *_: on_status("Mengunduh model YOLO dari server..."), 0
            )
        _download_yolo_from_server(app_ref.server_url, app_ref.api_token, cache_path)

    candidates = [cache_path, *YOLO_MODEL_CANDIDATES]
    for candidate in candidates:
        try:
            if candidate.exists():
                return YOLO(str(candidate))
        except Exception:
            continue
    return None


def _corner_points(cx, cy, sx, sy, length, radius, steps=8):
    """Titik siku membulat. (cx, cy) = sudut kotak, sx/sy = arah ke dalam."""
    pts = [cx, cy + sy * length]
    ox, oy = cx + sx * radius, cy + sy * radius
    for i in range(steps + 1):
        a = math.pi / 2 * i / steps
        pts += [ox - sx * radius * math.cos(a), oy - sy * radius * math.sin(a)]
    pts += [cx + sx * length, cy]
    return pts


class _DiagonalScanButton(ButtonBehavior, Widget):
    """Tombol Cargo Scan berbentuk diamond."""

    primary = BooleanProperty(True)

    def __init__(self, text="Cargo Scan", **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self._label = CoreLabel(
            text=text.upper().replace(" ", "\n"),
            font_size=sp(11.5),
            bold=True,
            halign="center",
            valign="middle",
        )
        self._label.refresh()
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw)
        self._redraw()

    def _redraw(self, *_):
        self.canvas.clear()
        if self.width <= 1 or self.height <= 1:
            return
        pressed = self.state == "down"
        x, y, w, h = self.x, self.y, self.width, self.height

        with self.canvas:
            cx, cy = x + w * 0.5, y + h * 0.5
            points = [cx, y + h, x + w, cy, cx, y, x, cy]

            Color(*(C_GREEN_SOFT if pressed else C_GREEN))
            # Quad memakai urutan titik keliling: atas, kanan, bawah, kiri
            Quad(points=points)
            Color(0.72, 1.0, 0.85, 0.9)
            Line(points=points, close=True, width=dp(1.1), joint="round")

            lw, lh = self._label.texture.size
            Color(0.01, 0.08, 0.04, 1)
            Rectangle(
                texture=self._label.texture,
                pos=(cx - lw * 0.5, cy - lh * 0.5),
                size=(lw, lh),
            )


class _CircleResetButton(ButtonBehavior, Widget):
    """Tombol lingkaran di sebelah kanan Cargo Scan dengan ikon reset."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw)
        self._redraw()

    def _redraw(self, *_):
        self.canvas.clear()
        if self.width <= 1 or self.height <= 1:
            return
        d = min(self.width, self.height)
        cx = self.x + self.width * 0.5
        cy = self.y + self.height * 0.5
        r = d * 0.5
        pressed = self.state == "down"

        with self.canvas:
            if pressed:
                Color(0.10, 0.22, 0.16, 0.95)
            else:
                Color(0.04, 0.07, 0.055, 0.78)
            Ellipse(pos=(cx - r, cy - r), size=(d, d))

            Color(1, 1, 1, 0.16)
            Line(circle=(cx, cy, max(dp(4), r - dp(0.6))), width=dp(1))

            ir = max(dp(6), r * 0.44)
            Color(0.85, 1.0, 0.92, 1.0)
            Line(circle=(cx, cy, ir, 35, 325), width=dp(1.8))

            ang = math.radians(90 - 325)
            ax = cx + ir * math.cos(ang)
            ay = cy + ir * math.sin(ang)
            head = max(dp(3.5), ir * 0.45)
            Line(
                points=[
                    ax - head * 0.7, ay + head * 0.4,
                    ax, ay,
                    ax + head * 0.6, ay + head * 0.5,
                ],
                width=dp(1.7),
            )


class _IconActionButton(ButtonBehavior, Widget):
    """Tombol ikon modern untuk Kamera ('camera') dan Tutup ('close')."""

    def __init__(self, icon_type="camera", danger=False, **kwargs):
        super().__init__(**kwargs)
        self.icon_type = icon_type
        self.danger = danger
        self.bind(pos=self._redraw, size=self._redraw, state=self._redraw)
        self._redraw()

    def _redraw(self, *_):
        self.canvas.clear()
        if self.width <= 1 or self.height <= 1:
            return
        x, y, w, h = self.x, self.y, self.width, self.height
        rad = h * 0.5
        pressed = self.state == "down"

        with self.canvas:
            if self.danger:
                Color(1.0, 0.36, 0.40, 0.34 if pressed else 0.16)
                ic_color = (1.0, 0.66, 0.68, 1.0)
            else:
                Color(1, 1, 1, 0.20 if pressed else 0.08)
                ic_color = (0.92, 0.97, 0.94, 1.0)
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[rad])

            cx, cy = x + w * 0.5, y + h * 0.5
            Color(*ic_color)

            if self.icon_type == "close":
                pad = min(w, h) * 0.26
                Line(points=[cx - pad, cy - pad, cx + pad, cy + pad], width=dp(2.0))
                Line(points=[cx - pad, cy + pad, cx + pad, cy - pad], width=dp(2.0))
            else:
                bw = min(w * 0.56, dp(22))
                bh = min(h * 0.44, dp(15))
                bx = cx - bw * 0.5
                by = cy - bh * 0.52
                Line(rectangle=(bx, by, bw, bh), width=dp(1.6))

                tw = bw * 0.34
                th = max(dp(2.5), bh * 0.24)
                Line(rectangle=(bx + bw * 0.16, by + bh, tw, th), width=dp(1.4))

                lr = min(bw, bh) * 0.28
                Line(circle=(cx, by + bh * 0.5, max(dp(2.5), lr)), width=dp(1.5))


class VisionHudOverlay(Widget):
    has_object = BooleanProperty(False)
    box_norm = ListProperty([0.28, 0.32, 0.72, 0.68])
    track_label = StringProperty("CARGO TARGET")
    info_text = StringProperty("")
    copy_text = StringProperty("")  # teks lengkap yang akan disalin
    copied = BooleanProperty(False)  # True sesaat setelah tombol ditekan
    cargo_thinking = BooleanProperty(False)
    scanning_active = BooleanProperty(False)
    scan_progress = NumericProperty(0.0)
    cooldown_remaining = NumericProperty(0.0)
    scan_snapshot = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._pulse = 0.0
        self._copy_rect = None  # area tombol Salin (x, y, w, h)
        self._copied_ev = None
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            has_object=self._redraw,
            box_norm=self._redraw,
            track_label=self._redraw,
            info_text=self._redraw,
            copy_text=self._redraw,
            copied=self._redraw,
            cargo_thinking=self._redraw,
            scanning_active=self._redraw,
            scan_progress=self._redraw,
            cooldown_remaining=self._redraw,
            scan_snapshot=self._redraw,
        )
        self._tick_ev = Clock.schedule_interval(self._tick, 1 / 20)

    def stop(self):
        self._tick_ev.cancel()
        if self._copied_ev is not None:
            self._copied_ev.cancel()

    def on_copy_text(self, *_):
        # hasil baru / dihapus: kembalikan tombol ke "Salin"
        if self._copied_ev is not None:
            self._copied_ev.cancel()
            self._copied_ev = None
        self.copied = False

    def copy_button_hit(self, x, y) -> bool:
        if self._copy_rect is None:
            return False
        rx, ry, rw, rh = self._copy_rect
        return rx <= x <= rx + rw and ry <= y <= ry + rh

    def copy_result(self) -> bool:
        if not self.copy_text:
            return False
        Clipboard.copy(self.copy_text)
        if self._copied_ev is not None:
            self._copied_ev.cancel()
        self.copied = True
        self._copied_ev = Clock.schedule_once(
            lambda *_: setattr(self, "copied", False), 1.6
        )
        return True

    def _tick(self, _dt):
        self._pulse = (self._pulse + 0.08) % 6.2831853
        if (
                self.has_object
                or self.cargo_thinking
                or self.scanning_active
                or self.info_text
                or self.cooldown_remaining > 0
                or self.scan_snapshot is not None
        ):
            self._redraw()

    def _redraw(self, *_):
        self.canvas.clear()
        self._copy_rect = None
        if self.width <= 1 or self.height <= 1:
            return

        mx = dp(18)
        v_bottom = self.y + dp(122)
        v_top = self.y + self.height - dp(96)
        v_left = self.x + mx
        v_right = self.x + self.width - mx
        v_len = dp(16)

        with self.canvas:
            Color(1, 1, 1, 0.28)
            if v_top > v_bottom + v_len:
                for vx, vy, sx, sy in (
                        (v_left, v_top, 1, -1), (v_right, v_top, -1, -1),
                        (v_left, v_bottom, 1, 1), (v_right, v_bottom, -1, 1),
                ):
                    Line(points=_corner_points(vx, vy, sx, sy, v_len, dp(8)), width=dp(1.1))

            if not self.has_object:
                return

            nx0, ny0, nx1, ny1 = self.box_norm
            x = self.x + max(0.0, min(1.0, nx0)) * self.width
            y = self.y + max(0.0, min(1.0, ny0)) * self.height
            w = max(dp(48), (max(0.0, min(1.0, nx1)) - max(0.0, min(1.0, nx0))) * self.width)
            h = max(dp(48), (max(0.0, min(1.0, ny1)) - max(0.0, min(1.0, ny0))) * self.height)

            pad = dp(3)
            ix = x + pad
            iy = y + pad
            iw = max(dp(8), w - pad * 2)
            ih = max(dp(8), h - pad * 2)

            if self.scan_snapshot is not None:
                # Rectangle mengikuti arah tekstur, jadi gambar tidak terbalik
                Color(1, 1, 1, 1)
                Rectangle(texture=self.scan_snapshot, pos=(ix, iy), size=(iw, ih))
                Color(0.13, 0.89, 0.48, 0.07)
                Rectangle(pos=(ix, iy), size=(iw, ih))

            pulse_alpha = 0.75 + 0.25 * math.sin(self._pulse)
            c_len = min(dp(20), w * 0.26, h * 0.26)
            c_w = dp(2.2) if self.scanning_active else dp(1.8)

            if self.scanning_active:
                Color(0.35, 1.0, 0.72, 0.98)
            elif self.cooldown_remaining > 0:
                Color(0.20, 0.88, 0.65, 0.88)
            else:
                Color(0.22, 0.96, 0.56, pulse_alpha)

            c_rad = min(dp(12), c_len * 0.7)
            for kx, ky, sx, sy in (
                    (x, y, 1, 1), (x + w, y, -1, 1),
                    (x, y + h, 1, -1), (x + w, y + h, -1, -1),
            ):
                Line(points=_corner_points(kx, ky, sx, sy, c_len, c_rad), width=c_w, cap="round")

            if self.scanning_active:
                scan_y = iy + (1.0 - self.scan_progress) * ih
                trail_h = min(dp(22), ih * 0.24)

                Color(0.13, 0.89, 0.48, 0.12)
                Rectangle(
                    pos=(ix, max(iy, min(iy + ih - trail_h, scan_y - trail_h * 0.5))),
                    size=(iw, trail_h),
                )
                Color(0.65, 1.0, 0.82, 0.98)
                Line(points=[ix + dp(6), scan_y, ix + iw - dp(6), scan_y], width=dp(1.5), cap="round")

            if self.scanning_active:
                pill_txt = "SCANNING"
            elif self.cooldown_remaining > 0:
                pill_txt = f"HOLD {self.cooldown_remaining:.1f}s"
            else:
                pill_txt = self.track_label or "TARGET"

            lbl_pill = CoreLabel(text=pill_txt, font_size=sp(10.5), bold=True)
            lbl_pill.refresh()
            pw, ph = lbl_pill.texture.size
            px = max(self.x + dp(12), min(self.x + self.width - pw - dp(24), x))
            py = min(self.y + self.height - ph - dp(72), y + h + dp(6))

            Color(0.03, 0.06, 0.045, 0.84)
            RoundedRectangle(
                pos=(px - dp(9), py - dp(4)), size=(pw + dp(18), ph + dp(8)),
                radius=[(ph + dp(8)) / 2],
            )
            Color(0.86, 0.97, 0.91, 1.0)
            Rectangle(texture=lbl_pill.texture, pos=(px, py), size=(pw, ph))

            if self.info_text:
                wrap_w = min(dp(220), max(dp(150), self.width * 0.56))
                lbl_info = CoreMarkupLabel(
                    text=self.info_text,
                    font_size=sp(12),
                    text_size=(wrap_w, None),
                    halign="left",
                    valign="top",
                )
                lbl_info.refresh()
                iw_t, ih_t = lbl_info.texture.size
                pad_t = dp(10)
                show_copy = bool(self.copy_text) and not self.cargo_thinking
                btn_h = dp(32)
                btn_gap = dp(8)
                box_w = iw_t + pad_t * 2
                box_h = ih_t + pad_t * 2
                if show_copy:
                    box_w = max(box_w, dp(120))
                    box_h += btn_gap + btn_h

                right_x = x + w + dp(8)
                left_x = x - box_w - dp(8)
                min_x = self.x + dp(10)
                max_x = self.x + self.width - box_w - dp(10)
                min_y = self.y + dp(122)
                max_y = self.y + self.height - box_h - dp(86)

                side_y = max(min_y, min(max_y, y + h - box_h))
                center_x = max(min_x, min(max_x, x + (w - box_w) / 2))
                if right_x <= max_x:
                    ix_t, iy_t = right_x, side_y
                elif left_x >= min_x:
                    ix_t, iy_t = left_x, side_y
                elif y - box_h - dp(8) >= min_y:
                    ix_t, iy_t = center_x, y - box_h - dp(8)
                elif y + h + dp(34) <= max_y:
                    ix_t, iy_t = center_x, y + h + dp(34)
                else:
                    ix_t, iy_t = center_x, min_y

                Color(0.13, 0.89, 0.48, 0.40)
                if ix_t >= x + w:
                    Line(points=[x + w, iy_t + box_h * 0.5, ix_t, iy_t + box_h * 0.5], width=dp(1.1))
                elif ix_t + box_w <= x:
                    Line(points=[x, iy_t + box_h * 0.5, ix_t + box_w, iy_t + box_h * 0.5], width=dp(1.1))
                elif iy_t + box_h <= y:
                    Line(points=[x + w * 0.5, y, x + w * 0.5, iy_t + box_h], width=dp(1.1))

                Color(0.04, 0.07, 0.055, 0.93)
                RoundedRectangle(pos=(ix_t, iy_t), size=(box_w, box_h), radius=[dp(14)])
                Color(0.13, 0.89, 0.48, 0.35)
                Line(rounded_rectangle=(ix_t, iy_t, box_w, box_h, dp(14)), width=dp(1))
                Color(0.92, 1.0, 0.95, 1.0)
                Rectangle(
                    texture=lbl_info.texture,
                    pos=(ix_t + pad_t, iy_t + box_h - pad_t - ih_t),
                    size=(iw_t, ih_t),
                )

                if show_copy:
                    bx, by = ix_t + pad_t, iy_t + pad_t
                    bw = box_w - pad_t * 2
                    self._copy_rect = (bx, by, bw, btn_h)

                    Color(*(C_GREEN_SOFT if self.copied else C_GREEN))
                    RoundedRectangle(pos=(bx, by), size=(bw, btn_h), radius=[dp(10)])

                    lbl_copy = CoreLabel(
                        text="Tersalin" if self.copied else "Salin",
                        font_size=sp(12), bold=True,
                    )
                    lbl_copy.refresh()
                    cw, ch = lbl_copy.texture.size
                    Color(0.01, 0.08, 0.04, 1)
                    Rectangle(
                        texture=lbl_copy.texture,
                        pos=(bx + (bw - cw) / 2, by + (btn_h - ch) / 2),
                        size=(cw, ch),
                    )


class VisionTechModal(ModalView):
    """Vision Tech: tap-to-target, potongan gambar saat scan + hilang saat cooldown habis."""

    def __init__(self, app_ref, **kwargs):
        super().__init__(
            size_hint=(1, 1),
            background="",
            background_color=[0, 0, 0, 0],
            overlay_color=[0, 0, 0, 0.92],
            **kwargs,
        )
        self.app_ref = app_ref
        self._cam_index = 0
        self._running = False
        self._poll_ev = None
        self._cap = None
        self._kivy_cam = None
        self._android_preview = None
        self._current_box_norm = [0.28, 0.34, 0.72, 0.66]
        self._target_box_norm = [0.28, 0.34, 0.72, 0.66]
        self._box_lerp_alpha = 0.32
        self._cargo_busy = False
        self._cargo_note = ""
        self._loader_hidden = False
        self._scan_locked_while_busy = False
        self._scan_lock_until = 0.0
        self.scan_hold_seconds = 3.5
        self._cooldown_ev = None
        self._scan_anim_ev = None
        self._scan_dir = 1.0

        root = FloatLayout()

        with root.canvas.before:
            Color(*hexc("#030604"))
            self._cam_bg = Rectangle(pos=root.pos, size=root.size)
        root.bind(
            pos=lambda w, s: setattr(self._cam_bg, "pos", s),
            size=lambda w, s: setattr(self._cam_bg, "size", s),
        )

        self.cam_container = FloatLayout(pos_hint={"x": 0, "y": 0})
        root.add_widget(self.cam_container)

        self.cam_view = KivyImage(
            allow_stretch=True,
            keep_ratio=True,
            color=(1, 1, 1, 0),
            pos_hint={"x": 0, "y": 0},
        )
        self.cam_container.add_widget(self.cam_view)

        self.hud = VisionHudOverlay(pos_hint={"x": 0, "y": 0})
        root.add_widget(self.hud)

        top_bar = Panel(
            orientation="horizontal",
            size_hint=(0.92, None),
            height=dp(46),
            radius=dp(23),
            bg=hexc("#0A100D", 0.80),
            border=[1, 1, 1, 0.10],
            padding=[dp(14), dp(5), dp(8), dp(5)],
            spacing=dp(8),
            pos_hint={"center_x": 0.5, "top": 0.96},
        )
        self.top_bar = top_bar
        self.vision_badge = Label(
            text="[b][color=#22E27A]•[/color]  VISION[/b]  [size=11sp][color=#84998D]MODE[/color][/size]",
            markup=True,
            font_size=sp(13),
            halign="left",
            valign="middle",
        )
        self.vision_badge.bind(size=lambda w, s: setattr(w, "text_size", s))

        self.btn_switch = _IconActionButton(
            icon_type="camera", danger=False, size_hint=(None, None), size=(dp(42), dp(34))
        )
        self.btn_switch.bind(on_release=lambda *_: self.switch_camera())

        self.btn_close = _IconActionButton(
            icon_type="close", danger=True, size_hint=(None, None), size=(dp(42), dp(34))
        )
        self.btn_close.bind(on_release=lambda *_: self.dismiss())

        top_bar.add_widget(self.vision_badge)
        top_bar.add_widget(self.btn_switch)
        top_bar.add_widget(self.btn_close)
        root.add_widget(top_bar)

        self.cargo_banner = Panel(
            orientation="horizontal",
            size_hint=(None, None),
            size=(dp(215), dp(34)),
            radius=dp(17),
            bg=hexc("#0A100D", 0.92),
            border=hexc("#22E27A", 0.40),
            padding=[dp(10), dp(3), dp(12), dp(3)],
            spacing=dp(6),
            pos_hint={"center_x": 0.5, "top": 0.88},
            opacity=0,
        )
        self.banner_dots = ThinkingDots()
        self.banner_label = Label(
            text="MEMINDAI OBJEK...",
            font_size=sp(11),
            bold=True,
            color=C_GREEN_SOFT,
            halign="left",
            valign="middle",
        )
        self.banner_label.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.cargo_banner.add_widget(self.banner_dots)
        self.cargo_banner.add_widget(self.banner_label)
        root.add_widget(self.cargo_banner)

        self.status_pill = Label(
            text="Ketuk area kamera lalu tekan Cargo Scan",
            font_size=sp(11),
            color=hexc("#C8EED6"),
            halign="center",
            valign="middle",
            size_hint=(0.90, None),
            height=dp(22),
            pos_hint={"center_x": 0.5, "y": 0.132},
        )
        with self.status_pill.canvas.before:
            Color(0.03, 0.06, 0.045, 0.72)
            status_bg = RoundedRectangle(radius=[dp(11)])

        def sync_status(label, *_):
            width = min(label.width, label.texture_size[0] + dp(24))
            status_bg.size = (width, label.height)
            status_bg.pos = (label.center_x - width / 2, label.y)

        # tanpa text_size: teks tetap di tengah dan latar mengikuti panjangnya
        self.status_pill.bind(pos=sync_status, size=sync_status, texture_size=sync_status)
        root.add_widget(self.status_pill)

        controls_layer = FloatLayout(
            size_hint=(1, None),
            height=dp(58),
            pos_hint={"x": 0, "y": 0.058},
        )
        self.bottom_bar = controls_layer

        self.btn_scan = _DiagonalScanButton(
            text="Cargo Scan",
            primary=True,
            size_hint=(None, None),
            size=(dp(92), dp(60)),
            pos_hint={"center_x": 0.46, "center_y": 0.5},
        )
        self.btn_scan.bind(on_release=lambda *_: self.trigger_cargo_scan())

        self.btn_reset = _CircleResetButton(
            size_hint=(None, None),
            size=(dp(42), dp(42)),
            pos_hint={"center_x": 0.74, "center_y": 0.5},
        )
        self.btn_reset.bind(on_release=lambda *_: self.reset_tracker())

        controls_layer.add_widget(self.btn_scan)
        controls_layer.add_widget(self.btn_reset)
        root.add_widget(controls_layer)

        self.loader_layer = FloatLayout(pos_hint={"x": 0, "y": 0})
        with self.loader_layer.canvas.before:
            Color(*hexc("#030604", 0.98))
            self._loader_bg = Rectangle(
                pos=self.loader_layer.pos, size=self.loader_layer.size
            )
        self.loader_layer.bind(pos=self._sync_loader_bg, size=self._sync_loader_bg)

        self.loader_particles = ParticleLayer(
            count=24, alpha=0.95, blobs=True, pos_hint={"x": 0, "y": 0}
        )
        self.loader_layer.add_widget(self.loader_particles)

        self.loader_logo = AnimatedLogo(
            logo_size=min(dp(120), Window.width * 0.30),
            pad=responsive(42),
            orbit=True,
            glow=1.15,
            pos_hint={"center_x": 0.5, "center_y": 0.58},
        )
        self.loader_logo.scale = 0.55
        self.loader_logo.alpha = 0
        self.loader_layer.add_widget(self.loader_logo)

        self.loader_title = Label(
            text="VISION MODE",
            font_size=sp(24),
            bold=True,
            color=hexc("#E9FFF1"),
            size_hint=(1, None),
            height=dp(36),
            pos_hint={"center_x": 0.5, "center_y": 0.42},
        )
        self.loader_layer.add_widget(self.loader_title)

        self.loader_bar = GlowBar(
            size_hint=(None, None),
            size=(min(dp(230), Window.width * 0.68), dp(4)),
            pos_hint={"center_x": 0.5, "center_y": 0.35},
        )
        self.loader_layer.add_widget(self.loader_bar)

        self.loader_status = Label(
            text="Menyiapkan Vision Mode...",
            font_size=sp(11.5),
            color=C_MUTED,
            size_hint=(1, None),
            height=dp(22),
            pos_hint={"center_x": 0.5, "center_y": 0.31},
        )
        self.loader_layer.add_widget(self.loader_status)

        root.add_widget(self.loader_layer)
        self.add_widget(root)

    def _is_touch_on_ui(self, touch) -> bool:
        for w in (self.top_bar, self.bottom_bar, self.loader_layer):
            if w.parent is not None and w.opacity > 0.05 and w.collide_point(*touch.pos):
                return True
        return False

    def on_touch_down(self, touch):
        # Tombol Salin dicek dulu agar ketukan tidak memindahkan target
        if not self._is_touch_on_ui(touch) and self.hud.copy_button_hit(*touch.pos):
            if self.hud.copy_result():
                self.status_pill.text = "Hasil scan disalin"
            return True
        if self._running and not self._is_touch_on_ui(touch):
            if not self._is_target_locked():
                self._place_target_at(touch.x, touch.y)
        return super().on_touch_down(touch)

    def _default_full_scan_box(self):
        # Area luas di tengah layar (aman dari top bar & dock bawah)
        return [0.14, 0.22, 0.86, 0.78]

    def _place_target_at(self, tx: float, ty: float):
        w = max(self.width, 1.0)
        h = max(self.height, 1.0)
        cx = max(0.0, min(1.0, tx / w))
        cy = max(0.0, min(1.0, ty / h))

        half_w = 0.20
        half_h = 0.14
        nx0 = max(0.04, min(0.96 - half_w * 2, cx - half_w))
        nx1 = nx0 + half_w * 2
        ny0 = max(0.18, min(0.84 - half_h * 2, cy - half_h))
        ny1 = ny0 + half_h * 2

        self._target_box_norm = [nx0, ny0, nx1, ny1]
        self.hud.track_label = "CARGO TARGET"
        self.hud.has_object = True
        self.status_pill.text = "Target siap — tekan Cargo Scan untuk memindai"

    def _sync_loader_bg(self, *_):
        self._loader_bg.pos = self.loader_layer.pos
        self._loader_bg.size = self.loader_layer.size

    def _set_loader_progress(self, value: float, status_text: str):
        if self._loader_hidden:
            return
        Animation(value=max(0.0, min(1.0, value)), d=0.25, t="out_cubic").start(
            self.loader_bar
        )
        self.loader_status.text = status_text

    def _hide_loader(self, *_):
        if self._loader_hidden:
            return
        self._loader_hidden = True
        self.loader_bar.value = 1.0
        self.loader_status.text = "Siap digunakan"

        def remove_loader(*_):
            stop_animations(self.loader_layer)
            if self.loader_layer.parent:
                self.loader_layer.parent.remove_widget(self.loader_layer)

        fade = Animation(opacity=0, d=0.3, t="in_out_cubic")
        fade.bind(on_complete=remove_loader)
        fade.start(self.loader_layer)

    def on_open(self):
        super().on_open()
        Animation(scale=1.0, d=0.65, t="out_back").start(self.loader_logo)
        Animation(alpha=1.0, d=0.4).start(self.loader_logo)
        self._set_loader_progress(0.35, "Meminta izin kamera...")
        Clock.schedule_once(self._hide_loader, 3.0)
        Clock.schedule_once(self._start_camera_flow, 0.2)

    def on_dismiss(self):
        self._stop_camera()
        self.hud.stop()
        stop_animations(self.loader_layer)
        super().on_dismiss()

    def _is_target_locked(self) -> bool:
        if self._scan_locked_while_busy:
            return True
        if time.monotonic() < self._scan_lock_until:
            return True
        return False

    def _remaining_cooldown(self) -> float:
        rem = self._scan_lock_until - time.monotonic()
        return rem if rem > 0.0 else 0.0

    def _start_post_scan_cooldown(self):
        self._scan_locked_while_busy = False
        self._scan_lock_until = time.monotonic() + self.scan_hold_seconds
        self.hud.cooldown_remaining = self._remaining_cooldown()
        if self._cooldown_ev is not None:
            self._cooldown_ev.cancel()
        self._cooldown_ev = Clock.schedule_interval(self._step_cooldown, 0.1)

    def _step_cooldown(self, _dt):
        rem = self._remaining_cooldown()
        self.hud.cooldown_remaining = rem
        if rem <= 0.0:
            self._cooldown_ev = None
            self._clear_scan_snapshot()
            if not self._cargo_busy:
                self.status_pill.text = "Ketuk area kamera lalu tekan Cargo Scan"
            return False
        self.status_pill.text = f"Terkunci · {rem:.1f}s"
        return True

    def _stop_cooldown(self):
        if self._cooldown_ev is not None:
            self._cooldown_ev.cancel()
            self._cooldown_ev = None
        self._scan_lock_until = 0.0
        self.hud.cooldown_remaining = 0.0

    def _apply_smooth_box(self, target_box):
        a = self._box_lerp_alpha
        cur = self._current_box_norm
        smoothed = [cur[i] + (target_box[i] - cur[i]) * a for i in range(4)]
        self._current_box_norm = smoothed
        self.hud.box_norm = smoothed

    def _start_scan_indicator(self):
        self._scan_dir = 1.0
        self.hud.scan_progress = 0.0
        self.hud.scanning_active = True
        if self._scan_anim_ev is not None:
            self._scan_anim_ev.cancel()
        self._scan_anim_ev = Clock.schedule_interval(self._step_scan_indicator, 1 / 30)

    def _step_scan_indicator(self, _dt):
        if not self.hud.scanning_active:
            return False
        step = 0.045 * self._scan_dir
        nxt = self.hud.scan_progress + step
        if nxt >= 1.0:
            nxt = 1.0
            self._scan_dir = -1.0
        elif nxt <= 0.0:
            nxt = 0.0
            self._scan_dir = 1.0
        self.hud.scan_progress = nxt
        return True

    def _stop_scan_indicator(self):
        if self._scan_anim_ev is not None:
            self._scan_anim_ev.cancel()
            self._scan_anim_ev = None
        self.hud.scanning_active = False
        self.hud.scan_progress = 0.0

    def _clear_scan_snapshot(self):
        self.hud.scan_snapshot = None

    def _start_camera_flow(self, *_):
        if platform == "android":
            try:
                perms_mod = importlib.import_module("android.permissions")
                Permission = perms_mod.Permission
                request_permissions = perms_mod.request_permissions
                check_permission = getattr(perms_mod, "check_permission", None)
                cam_perm = Permission.CAMERA
                if callable(check_permission) and not check_permission(cam_perm):
                    request_permissions(
                        [cam_perm],
                        lambda _p, grants: Clock.schedule_once(
                            lambda *_: self._init_android_camera(self._cam_index)
                            if (grants and all(grants))
                            else self._handle_no_camera("Izin kamera ditolak."),
                            0,
                        ),
                    )
                    return
            except Exception:
                pass
            self._init_android_camera(self._cam_index)
        else:
            self._init_desktop_camera(self._cam_index)

    def _handle_no_camera(self, msg: str):
        self.status_pill.text = f"{msg} Tekan Cargo Scan untuk memindai"
        self._hide_loader()

    def _android_rotation_angle(self, tex_w: int, tex_h: int) -> int:
        if Window.height >= Window.width and tex_w > tex_h:
            return 270 if self._cam_index == 1 else 90
        return 0

    def _rotate_kivy_texture(self, tex, angle_cw: int):
        if tex is None or not tex.pixels or angle_cw % 360 == 0:
            return tex
        try:
            from PIL import Image as PILImage  # type: ignore

            w, h = tex.size
            if w <= 0 or h <= 0:
                return tex
            img = PILImage.frombytes("RGBA", (w, h), tex.pixels).transpose(
                PILImage.FLIP_TOP_BOTTOM
            )
            img = img.rotate(-angle_cw, expand=True)
            if self._cam_index == 1:
                img = img.transpose(PILImage.FLIP_LEFT_RIGHT)
            img = img.transpose(PILImage.FLIP_TOP_BOTTOM)

            new_tex = Texture.create(size=img.size, colorfmt="rgba")
            new_tex.blit_buffer(img.tobytes(), colorfmt="rgba", bufferfmt="ubyte")
            return new_tex
        except Exception:
            return tex

    def _init_android_camera(self, idx: int):
        self._stop_camera()
        self._set_loader_progress(0.7, "Membuka kamera Android...")
        try:
            from kivy.uix.camera import Camera as KivyCamera

            kcam = KivyCamera(
                index=idx,
                resolution=(640, 480),
                play=True,
                allow_stretch=True,
                keep_ratio=False,
                pos_hint={"x": 0, "y": 0},
            )
            preview = KivyImage(
                allow_stretch=True,
                keep_ratio=True,
                pos_hint={"x": 0, "y": 0},
            )
            self._kivy_cam = kcam
            self._android_preview = preview
            self._current_box_norm = [0.28, 0.34, 0.72, 0.66]
            self._target_box_norm = [0.28, 0.34, 0.72, 0.66]
            self._scan_locked_while_busy = False
            self._stop_cooldown()
            self._clear_scan_snapshot()
            self.cam_container.clear_widgets()
            self.cam_container.add_widget(preview)
            self._running = True
            self._poll_ev = Clock.schedule_interval(self._poll_android_frame, 1 / 12)
            self._set_loader_progress(0.95, "Siap menandai target...")
            Clock.schedule_once(self._hide_loader, 0.35)
        except Exception as exc:
            self._handle_no_camera(f"Kamera Android gagal dibuka: {str(exc)[:45]}")

    def _poll_android_frame(self, _dt):
        if not self._running or self._kivy_cam is None:
            return
        tex = self._kivy_cam.texture
        if tex is None:
            return
        try:
            w, h = tex.size
            if w <= 0 or h <= 0 or not tex.pixels:
                return

            angle_cw = self._android_rotation_angle(w, h)
            rotated_tex = self._rotate_kivy_texture(tex, angle_cw)
            if rotated_tex is None or rotated_tex.width <= 0 or rotated_tex.height <= 0:
                return

            if self._android_preview is not None:
                self._android_preview.texture = rotated_tex
                self._android_preview.canvas.ask_update()

            if self._is_target_locked():
                self._apply_smooth_box(self._current_box_norm)
                self.hud.has_object = True
            elif self.hud.has_object:
                self._apply_smooth_box(self._target_box_norm)
        except Exception:
            pass

    def _init_desktop_camera(self, preferred_idx: int):
        self._stop_camera()
        if cv2 is None:
            self._handle_no_camera("OpenCV tidak tersedia.")
            return
        self._set_loader_progress(0.7, "Membuka kamera...")
        cap = None
        for idx in ([preferred_idx] + [i for i in (0, 1, 2) if i != preferred_idx]):
            try:
                c = cv2.VideoCapture(idx)
                if c is not None and c.isOpened():
                    ok, frame = c.read()
                    if ok and frame is not None:
                        self._cam_index = idx
                        cap = c
                        break
                    c.release()
            except Exception:
                continue

        if cap is None:
            self._handle_no_camera("Kamera tidak ditemukan.")
            return

        self._cap = cap
        self._running = True
        self._current_box_norm = [0.28, 0.34, 0.72, 0.66]
        self._target_box_norm = [0.28, 0.34, 0.72, 0.66]
        self._scan_locked_while_busy = False
        self._stop_cooldown()
        self._clear_scan_snapshot()
        self._poll_ev = Clock.schedule_interval(self._update_desktop_frame, 1 / 24)
        self._set_loader_progress(0.95, "Siap menandai target...")
        Clock.schedule_once(self._hide_loader, 0.25)

    def _update_desktop_frame(self, _dt):
        if not self._running or self._cap is None or cv2 is None:
            return
        ok, frame = self._cap.read()
        if not ok or frame is None:
            return
        if self._cam_index == 1:
            frame = cv2.flip(frame, 1)
        if self._is_target_locked():
            self._apply_smooth_box(self._current_box_norm)
            self.hud.has_object = True
        elif self.hud.has_object:
            self._apply_smooth_box(self._target_box_norm)

        rgba = cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)
        flipped = cv2.flip(rgba, 0)
        fh, fw = flipped.shape[:2]
        buf = flipped.tobytes()
        tex = self.cam_view.texture
        if tex is None or tex.size != (fw, fh):
            tex = Texture.create(size=(fw, fh), colorfmt="rgba")
            tex.blit_buffer(buf, colorfmt="rgba", bufferfmt="ubyte")
            self.cam_view.texture = tex
        else:
            tex.blit_buffer(buf, colorfmt="rgba", bufferfmt="ubyte")
        if self.cam_view.color[3] < 1:
            self.cam_view.color = (1, 1, 1, 1)
        self.cam_view.canvas.ask_update()

    def _stop_camera(self):
        self._running = False
        self._scan_locked_while_busy = False
        self._stop_cooldown()
        self._stop_scan_indicator()
        self._clear_scan_snapshot()
        if self._poll_ev is not None:
            self._poll_ev.cancel()
            self._poll_ev = None
        if self._kivy_cam is not None:
            try:
                self._kivy_cam.play = False
            except Exception:
                pass
            self._kivy_cam = None
        self._android_preview = None
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None

    def switch_camera(self):
        next_idx = (self._cam_index + 1) % 2
        self._cam_index = next_idx
        self.status_pill.text = f"Mengganti kamera ({next_idx})..."
        if platform == "android":
            self._init_android_camera(next_idx)
        else:
            self._init_desktop_camera(next_idx)

    def reset_tracker(self):
        self._current_box_norm = [0.28, 0.34, 0.72, 0.66]
        self._target_box_norm = [0.28, 0.34, 0.72, 0.66]
        self._cargo_note = ""
        self._scan_locked_while_busy = False
        self._stop_cooldown()
        self._stop_scan_indicator()
        self._clear_scan_snapshot()
        self.hud.has_object = False
        self.hud.track_label = "CARGO TARGET"
        self.hud.info_text = ""
        self.hud.copy_text = ""
        self.status_pill.text = "Ketuk area kamera lalu tekan Cargo Scan"

    def _set_cargo_thinking(self, thinking: bool):
        self._cargo_busy = thinking
        self.hud.cargo_thinking = thinking
        Animation(opacity=1 if thinking else 0, d=0.2).start(self.cargo_banner)
        if thinking:
            self._start_scan_indicator()
            self.status_pill.text = "CARGO sedang memindai..."
            self.app_ref.set_status("busy")
        else:
            self._stop_scan_indicator()
            self.app_ref.set_status("online" if self.app_ref.server_url else "offline")

    def _capture_target(self):
        """Potong target dari gambar yang sedang tampil di layar.

        Mengembalikan (tekstur untuk HUD, gambar BGR untuk dikirim ke server).
        """
        view = self._android_preview if platform == "android" else self.cam_view
        tex = view.texture if view is not None else None
        if tex is None:
            return None, None

        try:
            import numpy as np  # type: ignore

            tw, th = tex.size
            # Baris pertama pixels = bagian BAWAH gambar di layar
            frame = np.frombuffer(tex.pixels, dtype=np.uint8).reshape((th, tw, 4))

            # Area gambar di layar (bisa lebih kecil dari layar karena keep_ratio)
            dw, dh = view.norm_image_size
            left = view.center_x - dw / 2
            bottom = view.center_y - dh / 2
            hud = self.hud
            nx0, ny0, nx1, ny1 = self._current_box_norm

            def region(pad):
                x0 = int((hud.x + (nx0 - pad) * hud.width - left) / dw * tw)
                x1 = int((hud.x + (nx1 + pad) * hud.width - left) / dw * tw)
                y0 = int((hud.y + (ny0 - pad) * hud.height - bottom) / dh * th)
                y1 = int((hud.y + (ny1 + pad) * hud.height - bottom) / dh * th)
                part = frame[max(0, y0):max(0, min(th, y1)), max(0, x0):max(0, min(tw, x1))]
                if part.shape[0] < 8 or part.shape[1] < 8:
                    return frame
                return part

            shown = region(0.0)
            snapshot = Texture.create(size=(shown.shape[1], shown.shape[0]), colorfmt="rgba")
            snapshot.blit_buffer(shown.tobytes(), colorfmt="rgba", bufferfmt="ubyte")

            crop_bgr = None
            if cv2 is not None:
                # Dibalik sekali agar baris pertama = atas, sesuai format OpenCV
                upright = np.ascontiguousarray(region(0.06)[::-1])
                crop_bgr = cv2.cvtColor(upright, cv2.COLOR_RGBA2BGR)

            return snapshot, crop_bgr
        except Exception:
            return None, None

    def trigger_cargo_scan(self):
        """Dipicu saat tombol Cargo Scan ditekan."""
        if self._cargo_busy:
            return

        auto_expanded = False
        if not self.hud.has_object:
            auto_expanded = True
            full_box = self._default_full_scan_box()
            self._current_box_norm = list(full_box)
            self._target_box_norm = list(full_box)
            self.hud.box_norm = list(full_box)
            self.hud.track_label = "FULL SCAN"
            self.hud.has_object = True

        self._stop_cooldown()
        self._scan_locked_while_busy = True

        # buang hasil lama supaya tidak tersalin saat scan baru berjalan
        self.hud.info_text = ""
        self.hud.copy_text = ""

        snapshot, target_crop = self._capture_target()
        self.hud.scan_snapshot = snapshot
        label_hint = self.hud.track_label or "CARGO TARGET"
        self._set_cargo_thinking(True)

        def worker():
            note = ""
            answer = ""  # hanya terisi bila server memberi jawaban asli
            try:
                url = (self.app_ref.server_url or "").strip().rstrip("/")
                token = (self.app_ref.api_token or "").strip()
                if not url or not token:
                    note = "Atur alamat server & API token dulu."
                else:
                    b64_str = None
                    if target_crop is not None and cv2 is not None:
                        th, tw = target_crop.shape[:2]
                        max_side = 480
                        scale = min(1.0, max_side / max(tw, th, 1))
                        if scale < 1.0:
                            resized = cv2.resize(
                                target_crop,
                                (max(1, int(tw * scale)), max(1, int(th * scale))),
                            )
                        else:
                            resized = target_crop

                        ok, buf = cv2.imencode(
                            ".jpg", resized, [int(cv2.IMWRITE_JPEG_QUALITY), 78]
                        )
                        if ok:
                            b64_str = base64.b64encode(buf.tobytes()).decode("ascii")

                    payload = {
                        "message": (
                            f"Fokus pada objek utama di dalam area '{label_hint}' pada gambar ini. "
                            "Jawab tepat dua baris, tanpa sapaan dan tanpa markdown. "
                            "Baris 1: nama objek (maksimal 3 kata). "
                            "Baris 2: fungsi atau ciri yang terlihat, 1-2 kalimat jelas "
                            "(sekitar 15-22 kata)."
                        ),
                        "user_id": self.app_ref.user_id,
                        "user_name": self.app_ref.user_name or "Pengguna",
                    }
                    if b64_str:
                        payload["image_base64"] = b64_str
                        payload["image_name"] = "cargo_target_scan.jpg"
                        payload["image_mime"] = "image/jpeg"

                    resp = requests.post(
                        url + "/chat",
                        json=payload,
                        headers={"X-API-Key": token, "Accept": "application/json"},
                        timeout=REQUEST_TIMEOUT,
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    raw_ans = str(
                        data.get("response") or data.get("detail") or ""
                    ).strip()
                    note = raw_ans or "CARGO tidak memberikan deskripsi objek."
                    if data.get("success", True) and data.get("response"):
                        answer = re.sub(r"\*\*|`", "", str(data["response"])).strip()
            except requests.Timeout:
                note = "CARGO: Waktu respon habis, coba lagi."
            except requests.ConnectionError:
                note = "CARGO: Gagal terhubung ke server."
            except Exception as exc:
                note = f"CARGO: {str(exc)[:80]}"

            def apply_result(*_):
                try:
                    plain_note = re.sub(r"\[[^\]]*\]", "", note or "").strip()
                    title, body = shorten_scan_note(plain_note)
                    self._cargo_note = note
                    info = escape_markup(body)
                    if title:
                        info = f"[b][color=#8AF0B5]{escape_markup(title)}[/color][/b]\n{info}"
                    self.hud.info_text = info
                    self.hud.copy_text = answer
                    if note:
                        self.status_pill.text = "Hasil tampil di samping target"
                finally:
                    self._start_post_scan_cooldown()
                    self._set_cargo_thinking(False)

            Clock.schedule_once(apply_result, 0)

        threading.Thread(target=worker, daemon=True).start()


# ==========================================
# SPLASH
# ==========================================

class Splash(FloatLayout):
    """Intro: logo muncul membal, cincin orbit, judul diketik, loading bar."""

    PHRASES = (
        "Memuat modul inti...",
        "Menyiapkan antarmuka...",
        "Menyelaraskan konteks...",
        "Siap digunakan",
    )

    TITLE = "C.A.R.G.O"
    DURATION = 3.4

    def __init__(self, on_reveal, on_done, **kwargs):
        super().__init__(**kwargs)

        self._on_reveal = on_reveal
        self._on_done = on_done
        self._finished = False
        self._events = []
        self._typed = 0

        with self.canvas.before:
            Color(*hexc("#030604"))
            self._bg = Rectangle(pos=self.pos, size=self.size)

        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.add_widget(ParticleLayer(
            count=16, alpha=0.8, blobs=True, pos_hint={"x": 0, "y": 0}
        ))

        self.logo = AnimatedLogo(
            logo_size=min(dp(150), Window.width * 0.36, Window.height * 0.22),
            pad=responsive(52), orbit=True, glow=1.2,
            pos_hint={"center_x": 0.5, "center_y": 0.6}
        )
        self.logo.scale = 0.45
        self.logo.alpha = 0
        self.add_widget(self.logo)

        self.title = Label(
            text="", font_size=sp(30), bold=True, color=hexc("#E9FFF1"),
            size_hint=(1, None), height=dp(44),
            pos_hint={"center_x": 0.5, "center_y": 0.395}
        )
        self.add_widget(self.title)

        self.subtitle = Label(
            text="CONTEXT-AWARE RESPONSIVE\nGENERAL OPERATOR",
            font_size=sp(10.5), color=C_MUTED,
            halign="center", size_hint=(1, None), height=dp(36),
            pos_hint={"center_x": 0.5, "center_y": 0.345}, opacity=0
        )
        self.add_widget(self.subtitle)

        self.bar = GlowBar(
            size_hint=(None, None), size=(min(dp(240), Window.width * 0.72), dp(4)),
            pos_hint={"center_x": 0.5, "center_y": 0.275}, opacity=0
        )
        self.add_widget(self.bar)

        self.status = Label(
            text=self.PHRASES[0], font_size=sp(11), color=C_MUTED,
            size_hint=(1, None), height=dp(20),
            pos_hint={"center_x": 0.5, "center_y": 0.24}, opacity=0
        )
        self.add_widget(self.status)

        self.hint = Label(
            text="Ketuk untuk melewati", font_size=sp(10),
            color=hexc("#7A9484", 0.55), size_hint=(1, None),
            height=dp(20), pos_hint={"center_x": 0.5, "y": 0.04}
        )
        self.add_widget(self.hint)

        self.bar.bind(value=self._on_value)

        Animation(scale=1.0, d=0.95, t="out_back").start(self.logo)
        Animation(alpha=1.0, d=0.6).start(self.logo)

        self._later(1.0, self._begin_title)
        self._later(1.9, lambda *_: Animation(opacity=1, d=0.6).start(self.subtitle))
        self._later(0.6, self._begin_bar)
        self._later(self.DURATION, lambda *_: self.finish())

    def _sync_bg(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _later(self, delay, func):
        self._events.append(Clock.schedule_once(func, delay))

    def _begin_title(self, *_):
        self._events.append(Clock.schedule_interval(self._type_title, 0.11))

    def _type_title(self, *_):
        self._typed += 1
        self.title.text = self.TITLE[:self._typed]

        if self._typed >= len(self.TITLE):
            return False

    def _begin_bar(self, *_):
        Animation(opacity=1, d=0.4).start(self.bar)
        Animation(opacity=1, d=0.4).start(self.status)
        Animation(value=1.0, d=2.4, t="in_out_cubic").start(self.bar)

    def _on_value(self, _bar, value):
        index = min(int(value * len(self.PHRASES)), len(self.PHRASES) - 1)
        self.status.text = self.PHRASES[index]

    def on_touch_down(self, touch):
        self.finish()
        return True

    def finish(self, *_):
        if self._finished:
            return

        self._finished = True

        for event in self._events:
            event.cancel()

        self._on_reveal()

        fade = Animation(opacity=0, d=0.6, t="in_out_cubic")
        fade.bind(on_complete=self._remove)
        fade.start(self)

    def _remove(self, *_):
        stop_animations(self)

        if self.parent:
            self.parent.remove_widget(self)

        self._on_done()


# ==========================================
# PESAN CHAT
# ==========================================

class Row(BoxLayout):
    """Pembungkus pesan: muncul dengan fade + naik dari bawah."""

    def __init__(self, child, **kwargs):
        super().__init__(
            orientation="vertical", size_hint_y=None,
            padding=[0, dp(26), 0, 0], opacity=0, **kwargs
        )

        self.bind(minimum_height=self.setter("height"))
        self.add_widget(child)
        self.child = child

        Animation(
            opacity=1, padding=[0, 0, 0, 0], d=0.45, t="out_cubic"
        ).start(self)


class RoundedImage(ButtonBehavior, Widget):
    """Gambar bersudut membulat, dipotong rapi di tengah, bergaris hijau."""

    source = StringProperty("")

    def __init__(self, radius=dp(14), **kwargs):
        self.radius = radius
        self._tex = None
        super().__init__(size_hint=(None, None), **kwargs)
        with self.canvas:
            Color(*C_SURFACE2)
            self._bg = RoundedRectangle(radius=[radius])
            Color(1, 1, 1, 1)
            self._img = RoundedRectangle(radius=[radius])
            Color(*hexc("#22E27A", 0.55))
            self._line = Line(width=dp(1.1))
        self.bind(pos=self._draw, size=self._draw, source=self.reload)
        self.reload()

    def reload(self, *_):
        try:
            self._tex = CoreImage(self.source).texture if self.source else None
        except Exception:
            self._tex = None
        self._draw()

    @property
    def aspect(self):
        return self._tex.width / self._tex.height if self._tex else 4 / 3

    def _draw(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._line.rounded_rectangle = (*self.pos, *self.size, self.radius)

        if not self._tex or self.width <= 1 or self.height <= 1:
            self._img.size = (0, 0)
            return

        tw, th = self._tex.size
        ratio = self.width / self.height
        if tw / th > ratio:
            cw, ch = int(th * ratio), th
        else:
            cw, ch = tw, int(tw / ratio)

        self._img.texture = self._tex.get_region((tw - cw) // 2, (th - ch) // 2, cw, ch)
        self._img.pos = self.pos
        self._img.size = self.size


def show_image_viewer(path):
    """Tampilkan gambar layar penuh dengan panel tombol silang (×)."""

    class Viewer(ButtonBehavior, KivyImage):
        pass

    app = App.get_running_app()
    safe_top = getattr(app, "_safe_top", dp(24))

    modal = ModalView(
        size_hint=(1, 1),
        background="",
        background_color=[0, 0, 0, 0],
        overlay_color=[0, 0.02, 0.01, 0.96],
    )

    root = FloatLayout()

    image = Viewer(
        source=path,
        allow_stretch=True,
        keep_ratio=True,
        size_hint=(1, 1),
        pos_hint={"x": 0, "y": 0},
    )
    image.bind(on_release=lambda *_: modal.dismiss())
    root.add_widget(image)

    top_panel = Panel(
        orientation="horizontal",
        size_hint=(0.92, None),
        height=dp(48),
        radius=dp(24),
        bg=hexc("#0A100D", 0.88),
        border=hexc("#22E27A", 0.35),
        padding=[dp(14), dp(6), dp(8), dp(6)],
        spacing=dp(8),
        pos_hint={"center_x": 0.5, "top": 1.0 - (safe_top + dp(8)) / max(Window.height, 1)},
    )

    file_label = _line_label(
        Path(path).name if path else "Preview Gambar",
        sp(13),
        C_TEXT,
        dp(34),
        bold=True,
    )

    close_btn = _IconActionButton(
        icon_type="close",
        danger=True,
        size_hint=(None, None),
        size=(dp(36), dp(36)),
    )
    close_btn.bind(on_release=lambda *_: modal.dismiss())

    top_panel.add_widget(file_label)
    top_panel.add_widget(close_btn)
    root.add_widget(top_panel)

    modal.add_widget(root)
    app._open_modal(modal)

class UserBubble(BoxLayout):
    """Gelembung pesan pengguna (teks dan/atau gambar), rata kanan."""

    FONT = sp(15)

    def __init__(self, text="", image_path=None, **kwargs):
        super().__init__(size_hint_y=None, **kwargs)
        self.text = text or ""

        self.bubble = Panel(
            orientation="vertical", size_hint=(None, None), radius=dp(19),
            corners=[dp(19), dp(19), dp(6), dp(19)],
            bg=C_USER_BG, border=C_USER_BORDER, spacing=dp(4)
        )

        self.img_widget = None
        if image_path:
            self.img_widget = RoundedImage(source=image_path, radius=dp(15))
            self.img_widget.bind(
                on_release=lambda *_: show_image_viewer(image_path)
            )
            self.bubble.add_widget(self.img_widget)

        self.label = None
        if self.text:
            self.label = Label(
                text=self.text, size_hint=(None, None), color=hexc("#EAFBF0"),
                font_size=self.FONT, halign="left", valign="middle"
            )
            self.bubble.add_widget(self.label)

        self.add_widget(Widget())
        self.add_widget(self.bubble)
        self.bind(width=self._layout)
        self._layout()

    def _layout(self, *_):
        max_w = max(
            dp(100), min(self.width * 0.78, Window.width * 0.78) - responsive(24)
        )

        if self.img_widget is not None:
            w = min(max_w, dp(240))
            h = max(dp(120), min(dp(280), w / self.img_widget.aspect))
            self.img_widget.size = (w, h)

            total_h = h
            if self.label is not None:
                self.label.text_size = (w - dp(16), None)
                self.label.texture_update()
                self.label.size = (w, self.label.texture_size[1] + dp(10))
                total_h += self.label.height + dp(4)

            self.bubble.padding = [dp(4)] * 4
            self.bubble.size = (w + dp(8), total_h + dp(8))

        elif self.label is not None:
            natural_w, _ = measure_text(self.text, self.FONT)
            wrap_w = min(max_w, max(natural_w + dp(3), dp(20)))
            self.label.text_size = (wrap_w, None)
            self.label.texture_update()
            tw, th = self.label.texture_size
            self.label.size = (max(tw, 1), max(th, 1))
            self.bubble.padding = [dp(12), dp(10)]
            self.bubble.size = (max(dp(40), tw) + dp(24), th + dp(20))

        self.height = self.bubble.height


class AssistantBubble(BoxLayout):
    """Pesan CARGO: avatar logo, status, jawaban (diketik), tombol aksi."""

    def __init__(self, on_regenerate, on_grow, **kwargs):
        super().__init__(
            orientation="horizontal", size_hint_y=None,
            spacing=dp(2), **kwargs
        )

        self.on_regenerate = on_regenerate
        self.on_grow = on_grow

        self._full = ""
        self._shown = 0
        self._step = 2
        self._type_event = None
        self._error = False

        self.logo = AnimatedLogo(
            logo_size=min(dp(110), Window.width * 0.28, Window.height * 0.17),
            pad=responsive(38), orbit=True, glow=1.2,
            pos_hint={"center_x": 0.5, "center_y": 0.6}
        )
        wrap = AnchorLayout(
            anchor_y="top", size_hint=(None, 1), width=self.logo.width
        )
        wrap.add_widget(self.logo)

        self.col = BoxLayout(
            orientation="vertical", size_hint_y=None,
            spacing=dp(8), padding=[0, dp(8), 0, 0]
        )
        self.col.bind(minimum_height=self.col.setter("height"))

        self.status = Label(
            size_hint_y=None, height=dp(20), halign="left", valign="middle",
            color=C_MUTED, font_size=sp(12)
        )
        self.status.bind(
            width=lambda w, v: setattr(w, "text_size", (v, None)),
        )

        self.thinking = BoxLayout(
            size_hint_y=None, height=dp(26), spacing=dp(4)
        )
        self.thinking.add_widget(ThinkingDots())
        self.thinking_label = Label(
            text="CARGO sedang berpikir", color=C_MUTED, font_size=sp(13.5),
            halign="left", valign="middle"
        )
        self.thinking_label.bind(
            size=lambda w, s: setattr(w, "text_size", s)
        )
        self.thinking.add_widget(self.thinking_label)

        self.body = Label(
            size_hint_y=None, halign="left", valign="top",
            color=hexc("#DFEAE3"), font_size=sp(15), line_height=1.35, markup=True
        )
        self.body.bind(
            width=lambda w, v: setattr(w, "text_size", (v, None)),
            texture_size=lambda w, s: setattr(w, "height", s[1] + dp(2))
        )

        self.actions = BoxLayout(
            size_hint_y=None, height=dp(34), spacing=dp(8)
        )
        self.actions.add_widget(TextButton("Salin"))
        self.actions.add_widget(TextButton("Ulang"))
        self.actions.add_widget(Widget())
        self.actions.children[2].bind(on_release=lambda *_: self._copy())
        self.actions.children[1].bind(on_release=lambda *_: self._regen())

        self.add_widget(wrap)
        self.add_widget(self.col)

        self.bind(minimum_height=self.setter("height"))

        self._pulse = None

    def _show(self, *widgets):
        self.col.clear_widgets()

        for widget in widgets:
            self.col.add_widget(widget)

    def set_thinking(self):
        self._stop_typing()
        self._show(self.thinking)
        self.logo.set_active(True)

        self._pulse = Animation(opacity=0.45, d=0.8) + Animation(opacity=1, d=0.8)
        self._pulse.repeat = True
        self._pulse.start(self.thinking_label)

    def set_answer(self, text, error=False, animate=False):
        if self._pulse is not None:
            self._pulse.cancel(self.thinking_label)
            self._pulse = None

        self.logo.set_active(False)

        self._full = text
        self._error = error

        self.body.color = hexc("#FF8A8A") if error else hexc("#DFEAE3")

        if animate and text:
            self.status.text = "Terjadi kesalahan" if error else "Menulis jawaban..."
            self._show(self.status, self.body)

            self._shown = 0
            self._step = max(2, math.ceil(len(text) / 110))
            self.body.text = "[color=#7DFFB0][b]|[/b][/color]"

            self._type_event = Clock.schedule_interval(self._type_tick, 0.018)
        else:
            self._finish_typing(fade=False)

    def _type_tick(self, _dt):
        self._shown += self._step

        if self._shown >= len(self._full):
            self._stop_typing()
            self._finish_typing(fade=True)
        else:
            partial = format_cargo_response(self._full[:self._shown], error=self._error)
            self.body.text = f"{partial}[color=#7DFFB0][b]|[/b][/color]"

        self.on_grow()

    def _stop_typing(self):
        if self._type_event is not None:
            self._type_event.cancel()
            self._type_event = None

    def _finish_typing(self, fade):
        self.status.text = (
            "Terjadi kesalahan" if self._error else "Selesai berpikir"
        )
        self.body.text = format_cargo_response(self._full, error=self._error)

        self._show(self.status, self.body, self.actions)

        if fade:
            self.actions.opacity = 0
            Animation(opacity=1, d=0.45).start(self.actions)
        else:
            self.actions.opacity = 1

        self.on_grow()

    def on_parent(self, _widget, parent):
        if parent is None:
            self._stop_typing()

    def _copy(self):
        Clipboard.copy(self._full)
        App.get_running_app().toast("Jawaban disalin")

    def _regen(self):
        if callable(self.on_regenerate):
            self.on_regenerate()


class EmptyState(BoxLayout):
    """Tampilan awal: logo melayang, sapaan, dan saran cepat."""

    SUGGESTIONS = (
        "Apa saja yang bisa CARGO lakukan?",
        "Cek status sistem saya",
        "Bantu saya menulis sesuatu",
    )

    def __init__(self, name, on_pick, **kwargs):
        super().__init__(
            orientation="vertical", spacing=dp(8),
            padding=[dp(22), dp(8)], **kwargs
        )

        self.logo = AnimatedLogo(
            logo_size=dp(76), pad=dp(24), orbit=False, bob=True, glow=0.8
        )
        logo_wrap = AnchorLayout(
            size_hint_y=None, height=self.logo.height
        )
        logo_wrap.add_widget(self.logo)

        title = Label(
            text=f"Halo, {name}", font_size=sp(25), bold=True,
            color=C_TEXT, size_hint_y=None, height=dp(38)
        )
        subtitle = Label(
            text="Ada yang bisa saya bantu hari ini?",
            font_size=sp(14), color=C_MUTED, size_hint_y=None, height=dp(26)
        )

        self.add_widget(Widget())
        self.items = [logo_wrap, title, subtitle]

        for widget in self.items:
            self.add_widget(widget)

        self.add_widget(Widget(size_hint_y=None, height=dp(10)))

        for text in self.SUGGESTIONS:
            chip = Chip(text, on_pick)
            self.items.append(chip)
            self.add_widget(chip)

        self.add_widget(Widget())

        for widget in self.items:
            widget.opacity = 0

    def play(self, base_delay=0.0):
        for i, widget in enumerate(self.items):
            Clock.schedule_once(
                lambda _dt, w=widget: Animation(
                    opacity=1, d=0.55, t="out_cubic"
                ).start(w),
                base_delay + i * 0.13
            )


# ==========================================
# RIWAYAT PERCAKAPAN
# ==========================================

class HistoryStore:
    """Simpan percakapan ke history.json + salinan gambar di folder data app."""

    MAX_CHATS = 100

    def __init__(self, base_dir):
        self.base = Path(base_dir)
        self.path = self.base / "history.json"
        self.image_dir = self.base / "history_images"
        self.chats = self._load()

    def _load(self) -> list:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return [c for c in data if c.get("id") and c.get("messages")]
        except FileNotFoundError:
            return []
        except (OSError, ValueError, TypeError, AttributeError):
            # file rusak: amankan dulu agar tidak tertimpa
            try:
                self.path.replace(self.base / f"history_rusak_{int(time.time())}.json")
            except OSError:
                pass
            return []

    def _write(self):
        self.base.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.chats, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def _keep_image(self, image):
        """Salin gambar ke folder riwayat agar tetap ada walau aslinya dihapus."""
        if not image:
            return None
        if not image.get("saved"):
            self.image_dir.mkdir(parents=True, exist_ok=True)
            suffix = Path(image["name"]).suffix or ".jpg"
            dest = self.image_dir / f"{time.time_ns()}{suffix}"
            dest.write_bytes(base64.b64decode(image["b64"]))
            image["saved"] = str(dest)
        return image["saved"]

    def get(self, chat_id):
        return next((c for c in self.chats if c["id"] == chat_id), None)

    def save(self, chat_id, messages) -> str:
        """Simpan/perbarui satu percakapan; mengembalikan id-nya."""
        stored = [
            {
                "role": m["role"],
                "text": m["text"],
                "error": bool(m.get("error")),
                "image": self._keep_image(m.get("image")),
            }
            for m in messages
        ]

        chat = self.get(chat_id)
        if chat is None:
            first = " ".join(stored[0]["text"].split()) or "Percakapan gambar"
            chat = {
                "id": str(time.time_ns()),
                "title": first[:48] + ("…" if len(first) > 48 else ""),
            }
        else:
            self.chats.remove(chat)

        chat["updated"] = time.time()
        chat["messages"] = stored
        self.chats.insert(0, chat)

        while len(self.chats) > self.MAX_CHATS:
            self._remove_images(self.chats.pop())

        self._write()
        return chat["id"]

    def delete(self, chat_id):
        chat = self.get(chat_id)
        if chat is not None:
            self.chats.remove(chat)
            self._write()
            self._remove_images(chat)

    def _remove_images(self, chat):
        for message in chat["messages"]:
            if message.get("image"):
                try:
                    Path(message["image"]).unlink()
                except OSError:
                    pass


def history_group(stamp: float) -> str:
    days = (datetime.date.today() - datetime.date.fromtimestamp(stamp)).days
    if days <= 0:
        return "HARI INI"
    if days == 1:
        return "KEMARIN"
    if days <= 7:
        return "7 HARI TERAKHIR"
    return "LEBIH LAMA"


def _line_label(text, size, color, height, **kwargs):
    label = Label(
        text=text, font_size=size, color=color, size_hint_y=None, height=height,
        halign="left", valign="middle", shorten=True, shorten_from="right",
        **kwargs
    )
    label.bind(size=lambda w, s: setattr(w, "text_size", s))
    return label


class HistoryCard(ButtonBehavior, Panel):
    """Kartu percakapan di grid. Ketuk untuk membuka, tahan untuk menghapus."""

    HOLD = 0.55  # detik

    def __init__(self, chat, current, on_pick, on_delete, **kwargs):
        super().__init__(
            orientation="vertical", size_hint_y=None, radius=dp(18),
            bg=C_USER_BG if current else C_SURFACE,
            border=C_GREEN if current else C_BORDER,
            padding=dp(10), spacing=dp(6), **kwargs
        )
        self.chat = chat
        self.on_pick = on_pick
        self.on_delete = on_delete
        self.confirming = False
        self._hold_ev = None
        self._base_bg = list(self.bg)
        # tinggi mengikuti lebar, agar kartu tetap tegak seperti sketsa
        self.bind(width=lambda _w, width: setattr(self, "height", width * 1.5))
        self.bind(state=self._state)
        self._show_info()

    def _state(self, *_):
        self.bg = C_SURFACE2 if self.state == "down" else self._base_bg

    def _cancel_hold(self):
        if self._hold_ev is not None:
            self._hold_ev.cancel()
            self._hold_ev = None

    def on_press(self):
        self._cancel_hold()
        if not self.confirming:
            self._hold_ev = Clock.schedule_once(self._ask_delete, self.HOLD)

    def on_touch_move(self, touch):
        # jari bergeser berarti sedang menggulir, bukan menahan
        if touch.grab_current is self and (
                abs(touch.x - touch.ox) > dp(12) or abs(touch.y - touch.oy) > dp(12)):
            self._cancel_hold()
        return super().on_touch_move(touch)

    def on_release(self):
        self._cancel_hold()
        if not self.confirming:
            self.on_pick(self.chat["id"])

    def on_parent(self, _widget, parent):
        if parent is None:
            self._cancel_hold()

    @staticmethod
    def _text(text, size, color, **kwargs):
        label = Label(
            text=text, font_size=size, color=color,
            halign="left", valign="top", **kwargs
        )
        label.bind(size=lambda w, s: setattr(w, "text_size", s))
        return label

    def _show_info(self, *_):
        self.confirming = False
        self.clear_widgets()

        last = self.chat["messages"][-1]["text"]
        preview = " ".join(re.sub(r"[*`#]+", "", last).split())[:120]
        when = datetime.datetime.fromtimestamp(self.chat["updated"])
        today = when.date() == datetime.date.today()

        self.add_widget(self._text(
            self.chat["title"], sp(13), C_TEXT, bold=True,
            size_hint_y=None, height=dp(52), max_lines=3
        ))
        self.add_widget(self._text(preview, sp(11), C_MUTED))
        self.add_widget(_line_label(
            when.strftime("%H:%M" if today else "%d/%m/%y"),
            sp(10.5), C_GREEN_SOFT, dp(16)
        ))

    def _ask_delete(self, *_):
        self._hold_ev = None
        self.confirming = True
        self.clear_widgets()

        yes = TextButton("Hapus", primary=True, size_hint=(1, None), size=(0, dp(34)))
        no = TextButton("Batal", size_hint=(1, None), size=(0, dp(34)))
        yes.bind(on_release=lambda *_: self.on_delete(self.chat["id"]))
        no.bind(on_release=self._show_info)

        self.add_widget(Label(text="Hapus?", font_size=sp(13), color=C_ERR))
        self.add_widget(yes)
        self.add_widget(no)


class HistoryModal(ModalView):
    """Riwayat: judul + tombol X, grid 3 kolom, pencarian di bawah."""

    def __init__(self, app_ref, **kwargs):
        super().__init__(
            size_hint=(1, 1), background="", background_color=[0, 0, 0, 0],
            overlay_color=C_BG, **kwargs
        )
        self.app_ref = app_ref

        page = Panel(
            orientation="vertical", bg=C_BG, radius=0, spacing=dp(12),
            padding=[dp(14), app_ref._safe_top + dp(8),
                     dp(14), app_ref._safe_bottom]
        )

        header = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        title = _line_label("Riwayat Percakapan", sp(19), C_TEXT, dp(40), bold=True)
        close = _IconActionButton(
            icon_type="close", size_hint=(None, None), size=(dp(46), dp(36))
        )
        close.bind(on_release=lambda *_: self.dismiss())
        header.add_widget(title)
        header.add_widget(close)

        hint = _line_label(
            "Tahan kartu untuk menghapus", sp(11), C_MUTED, dp(16)
        )

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(2),
                            bar_color=hexc("#22E27A", 0.5))
        self.grid = GridLayout(cols=3, size_hint_y=None, spacing=dp(10))
        self.grid.bind(minimum_height=self.grid.setter("height"))
        scroll.add_widget(self.grid)

        search_box = Panel(
            size_hint=(0.82, None), height=dp(48), radius=dp(24),
            pos_hint={"center_x": 0.5},
            bg=C_SURFACE, border=hexc("#22E27A", 0.40), padding=[dp(10), 0]
        )
        self.search = TextInput(
            hint_text="Pencarian", multiline=False, halign="center",
            background_normal="", background_active="",
            background_color=[0, 0, 0, 0], foreground_color=C_TEXT,
            hint_text_color=hexc("#5E7C6B"), cursor_color=C_GREEN,
            padding=[dp(10), dp(14), dp(10), dp(8)], font_size=sp(14)
        )
        self.search.bind(text=lambda *_: self.refresh())
        search_box.add_widget(self.search)

        for widget in (header, hint, scroll, search_box):
            page.add_widget(widget)
        self.add_widget(page)
        self.refresh()

    def refresh(self):
        self.grid.clear_widgets()
        query = self.search.text.strip().lower()
        chats = [
            c for c in self.app_ref.history.chats
            if not query
            or query in c["title"].lower()
            or any(query in m["text"].lower() for m in c["messages"])
        ]

        self.grid.cols = 3 if chats else 1

        for chat in chats:
            self.grid.add_widget(HistoryCard(
                chat, chat["id"] == self.app_ref.chat_id,
                self._pick, self._delete
            ))

            # isi kolom kosong agar kartu tidak melebar saat jumlahnya kurang dari 3
        for _ in range(3 - len(chats)):
            self.grid.add_widget(Widget(size_hint_y=None, height=0))

        if not chats:
            self.grid.add_widget(Label(
                text="Tidak ada yang cocok." if query else
                "Belum ada riwayat.\nPercakapan akan tersimpan otomatis.",
                halign="center", font_size=sp(13.5), color=C_MUTED,
                size_hint_y=None, height=dp(120)
            ))
            return

        for chat in chats:
            self.grid.add_widget(HistoryCard(
                chat, chat["id"] == self.app_ref.chat_id,
                self._pick, self._delete
            ))

        # isi kolom kosong agar kartu tidak melebar saat jumlahnya kurang dari 3
        for _ in range(3 - len(chats)):
            self.grid.add_widget(Widget(size_hint_y=None, height=0))

    def _pick(self, chat_id):
        if self.app_ref.open_chat(chat_id):
            self.dismiss()

    def _delete(self, chat_id):
        self.app_ref.delete_chat(chat_id)
        self.refresh()



GREEN = hexc("#22E27A")
TEXT = hexc("#ECF4EF")
SURFACE = hexc("#141F19")
BORDER = hexc("#1F2F26")
DARK = hexc("#03140B")

HOLD_DELAY = 0.25  # lama tahan sampai menu muncul (detik)
HOVER_DELAY = 0.25  # lama jari di atas ikon sampai otomatis klik
RADIUS = dp(165)  # jarak ikon dari tombol
ITEM = dp(52)  # diameter ikon


class _Item(Widget):
    """Satu ikon bulat. kind: vision, new, history, signal, settings."""

    def __init__(self, kind, title, action, **kwargs):
        super().__init__(size_hint=(None, None), size=(ITEM, ITEM), **kwargs)
        self.kind, self.title, self.action = kind, title, action
        self.hot = False
        self.progress = 0.0
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *_):
        self.canvas.clear()
        cx, cy = self.center
        r = self.width / 2
        w = dp(1.7)

        with self.canvas:
            Color(*(GREEN if self.hot else SURFACE))
            Ellipse(pos=self.pos, size=self.size)
            Color(*(GREEN if self.hot else BORDER))
            Line(circle=(cx, cy, r), width=dp(1.2))

            if self.progress > 0:  # cincin hitung mundur
                Color(*TEXT)
                Line(circle=(cx, cy, r + dp(4), 0, 360 * self.progress), width=dp(2))

            Color(*(DARK if self.hot else TEXT))
            if self.kind == "vision":
                Line(ellipse=(cx - dp(11), cy - dp(7), dp(22), dp(14)), width=w)
                Ellipse(pos=(cx - dp(3.5), cy - dp(3.5)), size=(dp(7), dp(7)))
            elif self.kind == "new":
                Line(points=[cx - dp(9), cy, cx + dp(9), cy], width=dp(2))
                Line(points=[cx, cy - dp(9), cx, cy + dp(9)], width=dp(2))
            elif self.kind == "history":
                Line(circle=(cx, cy, dp(10)), width=w)
                Line(points=[cx, cy + dp(6), cx, cy, cx + dp(5), cy - dp(2)], width=w)
            elif self.kind == "signal":
                base = cy - dp(8)
                Ellipse(pos=(cx - dp(2), base - dp(2)), size=(dp(4), dp(4)))
                for rad in (dp(8), dp(14)):
                    Line(circle=(cx, base, rad, -50, 50), width=w)
            else:  # settings (roda gigi)
                Line(circle=(cx, cy, dp(7)), width=w)
                Line(circle=(cx, cy, dp(2.5)), width=w)
                for i in range(8):
                    a = i * math.pi / 4
                    c, s = math.cos(a), math.sin(a)
                    Line(points=[cx + c * dp(8), cy + s * dp(8),
                                 cx + c * dp(11.5), cy + s * dp(11.5)], width=dp(2))


class _Overlay(Widget):
    """Latar gelap + ikon yang menyebar dalam busur seperempat lingkaran."""

    def __init__(self, origin, items, **kwargs):
        super().__init__(**kwargs)
        with self.canvas:
            Color(0, 0, 0, 0.72)
            Rectangle(pos=(0, 0), size=Window.size)

        ox, oy = origin
        self.items = []
        for i, (kind, title, action) in enumerate(items):
            # dari kiri (180 derajat) sampai bawah (270 derajat)
            a = math.radians(180 + 90 * i / max(1, len(items) - 1))
            item = _Item(kind, title, action)
            item.center = origin
            self.add_widget(item)
            item.redraw()
            Animation(
                x=ox + RADIUS * math.cos(a) - ITEM / 2,
                y=oy + RADIUS * math.sin(a) - ITEM / 2,
                d=0.22, t="out_back",
            ).start(item)
            self.items.append(item)

        self.label = Label(
            text="Geser ke salah satu ikon", font_size=sp(14), bold=True,
            color=TEXT, size_hint=(None, None), size=(Window.width, dp(30)),
            pos=(0, oy - RADIUS - dp(80)),
        )
        self.add_widget(self.label)

    def on_touch_down(self, touch):
        return True  # blokir sentuhan lain selama menu terbuka


class RadialMenuButton(Widget):
    """Tombol bulat di header. Tahan untuk membuka menu lingkaran."""

    def __init__(self, items, host, on_hint=None, **kwargs):
        super().__init__(size_hint=(None, None), size=(dp(44), dp(44)), **kwargs)
        self.items, self.host, self.on_hint = items, host, on_hint
        self.overlay = None
        self._touch = None
        self._hold_ev = None
        self._hover_ev = None
        self._hover = None
        self.bind(pos=self._draw, size=self._draw)
        self._draw()

    def _draw(self, *_):
        self.canvas.clear()
        cx, cy = self.center
        with self.canvas:
            Color(*SURFACE)
            Ellipse(pos=(cx - dp(19), cy - dp(19)), size=(dp(38), dp(38)))
            Color(*(GREEN if self._touch else BORDER))
            Line(circle=(cx, cy, dp(19)), width=dp(1.3))
            Color(*GREEN)
            for dx in (-dp(5), dp(5)):
                for dy in (-dp(5), dp(5)):
                    Ellipse(pos=(cx + dx - dp(3), cy + dy - dp(3)), size=(dp(6), dp(6)))

    # ----- sentuhan -----

    def on_touch_down(self, touch):
        if self._touch or not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        touch.grab(self)
        self._touch = touch
        self._hold_ev = Clock.schedule_once(self._open, HOLD_DELAY)
        self._draw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return touch is self._touch
        if self.overlay:
            self._set_hover(self._item_at(*touch.pos))
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return touch is self._touch
        touch.ungrab(self)
        if touch is not self._touch:
            return True  # menu sudah ditutup lebih dulu
        if self.overlay:
            item = self._item_at(*touch.pos)
            if item:
                self._activate(item)  # dilepas tepat di ikon
            else:
                self.close()
        else:
            self.close()
            if self.on_hint:
                self.on_hint("Tahan tombol untuk membuka menu")
        return True

    # ----- menu -----

    def _open(self, *_):
        self._hold_ev = None
        origin = self.to_window(*self.center)
        self.overlay = _Overlay(origin, self.items)
        self.host.add_widget(self.overlay)

    def _item_at(self, x, y):
        for item in self.overlay.items:
            if math.hypot(x - item.center_x, y - item.center_y) <= ITEM / 2 + dp(6):
                return item
        return None

    def _set_hover(self, item):
        if item is self._hover:
            return
        self._clear_hover()
        self._hover = item
        if item:
            item.hot = True
            self.overlay.label.text = item.title
            item.redraw()
            self._hover_ev = Clock.schedule_interval(self._step_hover, 1 / 60)

    def _step_hover(self, dt):
        item = self._hover
        item.progress = min(1.0, item.progress + dt / HOVER_DELAY)
        item.redraw()
        if item.progress >= 1.0:
            self._activate(item)
            return False

    def _clear_hover(self):
        if self._hover_ev:
            self._hover_ev.cancel()
            self._hover_ev = None
        if self._hover:
            self._hover.hot = False
            self._hover.progress = 0.0
            self._hover.redraw()
            self._hover = None
            self.overlay.label.text = "Geser ke salah satu ikon"

    def _activate(self, item):
        action = item.action
        self.close()
        Clock.schedule_once(lambda *_: action(), 0.05)

    def close(self):
        """Tutup menu dan batalkan semua timer."""
        if self._hold_ev:
            self._hold_ev.cancel()
            self._hold_ev = None
        self._clear_hover()
        if self.overlay:
            self.host.remove_widget(self.overlay)
            self.overlay = None
        self._touch = None
        self._draw()


class TransitionEdge(Widget):
    """Garis cahaya + percikan yang mengikuti tepi panel saat transisi.

    Instruksi canvas dibuat sekali lalu hanya digeser, supaya ringan.
    """

    SPARKS = 10

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        with self.canvas:
            self._glow_c = Color(*GREEN_RGB, 0)
            self._glow = Rectangle(texture=glow_texture())
            self._line_c = Color(*C_GREEN_SOFT[:3], 0)
            self._line = Rectangle()
            self._sparks = [
                (Color(*GREEN_RGB, 0), Ellipse(),
                 random.random(), random.uniform(-1.0, 1.0))
                for _ in range(self.SPARKS)
            ]

    def update(self, progress):
        width, height = Window.size
        x = width * (1.0 - progress)
        strength = math.sin(math.pi * max(0.0, min(1.0, progress)))

        self._glow_c.a = 0.55 * strength
        self._glow.pos = (x - dp(55), -height * 0.15)
        self._glow.size = (dp(110), height * 1.3)

        self._line_c.a = 0.9 * strength
        self._line.pos = (x - dp(1), 0)
        self._line.size = (dp(2), height)

        for color, dot, fy, spread in self._sparks:
            r = dp(1.5) + dp(1.5) * abs(spread)
            color.a = strength * (1.0 - 0.5 * abs(spread))
            dot.pos = (
                x + spread * dp(38) * strength - r,
                height * ((fy + progress * 0.18 * spread) % 1.0) - r,
            )
            dot.size = (2 * r, 2 * r)


class VoiceOrb(Widget):
    """Lingkaran utama voice mode: logo CARGO <-> ikon orang."""

    person = NumericProperty(0.0)  # 0 = logo CARGO, 1 = ikon orang
    mode = StringProperty("idle")  # idle, listening, thinking, speaking
    intro = NumericProperty(1.0)  # animasi muncul: 0 -> 1

    def __init__(self, on_tap, **kwargs):
        super().__init__(**kwargs)
        self.on_tap = on_tap
        self._t = 0.0
        self._event = None
        self._radius = 0.0
        self.bind(pos=self._draw, size=self._draw, person=self._draw,
                  mode=self._on_mode, intro=self._draw)

    def on_parent(self, _widget, parent):
        if parent is None:
            self.stop()
        else:
            self.start()

    def start(self):
        if self._event is None:
            self._event = Clock.schedule_interval(self._tick, 1 / 30)

    def stop(self):
        if self._event is not None:
            self._event.cancel()
            self._event = None

    def play_intro(self):
        Animation.cancel_all(self, "intro")
        self.intro = 0.0
        (Animation(intro=0.0, d=0.1)
         + Animation(intro=1.0, d=0.6, t="out_back")).start(self)

    def _on_mode(self, *_):
        Animation.cancel_all(self, "person")
        target = 1.0 if self.mode == "listening" else 0.0
        Animation(person=target, d=0.3, t="out_cubic").start(self)
        self._draw()

    def _tick(self, dt):
        self._t += dt
        self._draw()

    def on_touch_down(self, touch):
        if math.hypot(touch.x - self.center_x,
                      touch.y - self.center_y) <= self._radius:
            self.on_tap()
            return True
        return False

    def _draw(self, *_):
        self.canvas.clear()
        if self.width <= 1 or self.height <= 1:
            return

        cx, cy = self.center
        r = self._radius = (
            min(self.width, self.height) * 0.34 * (0.4 + 0.6 * self.intro)
        )
        wave = 0.5 + 0.5 * math.sin(self._t * (5.0 if self.mode == "speaking" else 2.0))
        texture = logo_texture()

        with self.canvas:
            # gelombang kejut sekali jalan saat voice mode dibuka
            if self.intro < 1.0:
                burst = max(0.0, self.intro)
                Color(*GREEN_RGB, (1.0 - burst) * 0.8)
                Line(circle=(cx, cy, r * (1.0 + 0.7 * burst)), width=dp(2))

            # cahaya di belakang lingkaran
            strength = 0.16 if self.mode == "idle" else 0.22 + 0.16 * wave
            g = r * 1.55
            Color(*GREEN_RGB, strength)
            Rectangle(texture=glow_texture(), pos=(cx - g, cy - g), size=(2 * g, 2 * g))

            # gelombang saat mendengarkan / berbicara
            if self.mode in ("listening", "speaking"):
                for i in range(3):
                    phase = (self._t * 0.6 + i / 3) % 1.0
                    Color(*GREEN_RGB, (1 - phase) * 0.45)
                    Line(circle=(cx, cy, r * (1 + 0.38 * phase)), width=dp(1.2))

            Color(*C_SURFACE)
            Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
            Color(*GREEN_RGB, 0.45 if self.mode == "idle" else 0.95)
            Line(circle=(cx, cy, r), width=dp(1.6))

            # busur berputar saat memproses
            if self.mode == "thinking":
                head = (self._t * 220) % 360
                Color(*C_GREEN_SOFT)
                Line(circle=(cx, cy, r + dp(9), head, head + 80),
                     width=dp(2), cap="round")

            # logo CARGO
            logo_a = 1.0 - self.person
            if texture is not None:
                s = r * 1.15 * (1 + (0.05 * wave if self.mode == "speaking" else 0))
                Color(1, 1, 1, logo_a)
                Rectangle(texture=texture, pos=(cx - s / 2, cy - s / 2), size=(s, s))

            # ikon orang (kepala + bahu)
            if self.person > 0:
                Color(*GREEN_RGB, self.person)
                head_r = r * 0.21
                Ellipse(pos=(cx - head_r, cy + r * 0.07), size=(2 * head_r, 2 * head_r))
                bw, bh = r * 0.46, r * 0.44
                Ellipse(pos=(cx - bw, cy - 2 * bh), size=(2 * bw, 2 * bh),
                        angle_start=-90, angle_end=90)


class _MobileAudioRecorder:
    """Perekam audio untuk Android menggunakan MediaRecorder."""

    def __init__(self, output_dir: Path):
        self.output_dir = Path(output_dir)
        self.output_path: Path | None = None
        self._recorder = None
        self._started_at = 0.0

    def start_recording(self) -> None:
        if platform != "android":
            raise RuntimeError(
                "Perekaman suara di luar Android memerlukan modul core.voice.audio_manager."
            )

        autoclass = importlib.import_module("jnius").autoclass
        MediaRecorder = autoclass("android.media.MediaRecorder")
        AudioSource = autoclass("android.media.MediaRecorder$AudioSource")
        OutputFormat = autoclass("android.media.MediaRecorder$OutputFormat")
        AudioEncoder = autoclass("android.media.MediaRecorder$AudioEncoder")

        self.output_dir.mkdir(parents=True, exist_ok=True)
        out_file = self.output_dir / f"cargo_rec_{uuid.uuid4().hex}.m4a"

        recorder = MediaRecorder()
        recorder.setAudioSource(AudioSource.MIC)
        recorder.setOutputFormat(OutputFormat.MPEG_4)
        recorder.setAudioEncoder(AudioEncoder.AAC)
        recorder.setAudioChannels(1)
        recorder.setAudioEncodingBitRate(128000)
        recorder.setAudioSamplingRate(16000)
        recorder.setOutputFile(str(out_file))
        recorder.prepare()
        recorder.start()

        self._recorder = recorder
        self.output_path = out_file
        self._started_at = time.monotonic()

    def stop_recording(self) -> str:
        recorder = self._recorder
        self._recorder = None
        path = self.output_path
        self.output_path = None
        elapsed = time.monotonic() - self._started_at if self._started_at else 0.0
        self._started_at = 0.0

        if recorder is None:
            raise RuntimeError("Perekam suara belum aktif.")

        if elapsed < 0.35:
            try:
                recorder.stop()
            except Exception:
                pass
            try:
                recorder.reset()
                recorder.release()
            except Exception:
                pass
            if path is not None:
                try:
                    path.unlink(missing_ok=True)
                except Exception:
                    pass
            raise RuntimeError("Rekaman terlalu singkat. Tahan/bicara lebih lama lalu tekan SELESAI.")

        try:
            recorder.stop()
        finally:
            try:
                recorder.reset()
            except Exception:
                pass
            try:
                recorder.release()
            except Exception:
                pass

        if path is None or not path.is_file() or path.stat().st_size < 256:
            raise RuntimeError("Hasil rekaman suara kosong atau tidak valid.")
        return str(path)

    def cancel_recording(self) -> None:
        recorder = self._recorder
        self._recorder = None
        path = self.output_path
        self.output_path = None
        self._started_at = 0.0

        if recorder is not None:
            try:
                recorder.stop()
            except Exception:
                pass
            try:
                recorder.reset()
            except Exception:
                pass
            try:
                recorder.release()
            except Exception:
                pass

        if path is not None:
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass


def _post_with_ssl_fallback(url: str, **kwargs):
    """Kirim POST; bila gagal karena error SSL (_ssl.c:1081), coba ulang dengan verify=False."""
    try:
        return requests.post(url, **kwargs)
    except requests.exceptions.SSLError as ssl_exc:
        if "1081" not in str(ssl_exc) and "SSL" not in str(ssl_exc).upper():
            raise
        fallback_kwargs = dict(kwargs)
        fallback_kwargs["verify"] = False
        return requests.post(url, **fallback_kwargs)


def _transcribe_via_server(server_url: str, api_token: str, audio_path: str) -> str:
    try:
        from core.voice.speech_to_text import transcribe as local_transcribe

        return local_transcribe(server_url, api_token, audio_path)
    except ModuleNotFoundError:
        pass

    base_url = (server_url or "").strip().rstrip("/")
    token = (api_token or "").strip()
    if not base_url or not token:
        raise RuntimeError("Atur alamat server dan API token terlebih dahulu.")

    path_obj = Path(audio_path)
    if not path_obj.is_file():
        raise RuntimeError("File rekaman tidak ditemukan.")

    mime = mimetypes.guess_type(path_obj.name)[0] or "audio/mp4"
    with path_obj.open("rb") as audio_file:
        resp = _post_with_ssl_fallback(
            f"{base_url}/speech/transcribe",
            files={"audio": (path_obj.name, audio_file, mime)},
            headers={"X-API-Key": token, "Accept": "application/json"},
            timeout=REQUEST_TIMEOUT,
        )

    if resp.status_code >= 400:
        try:
            payload = resp.json()
            detail = payload.get("detail") if isinstance(payload, dict) else resp.text
        except Exception:
            detail = resp.text
        if resp.status_code == 422:
            raise RuntimeError(
                str(detail or "Ucapan tidak terdeteksi (422). Coba bicara lebih jelas dan lebih lama.")
            )
        raise RuntimeError(str(detail or f"HTTP {resp.status_code}"))

    data = resp.json()
    if not isinstance(data, dict) or data.get("success") is False:
        raise RuntimeError(str((data or {}).get("detail") or "Transkripsi gagal."))
    text = str(data.get("text") or "").strip()
    if not text:
        raise RuntimeError("Ucapan tidak terdeteksi. Coba bicara lebih jelas.")
    return text


def _synthesize_via_server(server_url: str, api_token: str, text: str) -> bytes:
    try:
        from core.voice.text_to_speech import synthesize as local_synthesize

        return local_synthesize(server_url, api_token, text)
    except ModuleNotFoundError:
        pass

    base_url = (server_url or "").strip().rstrip("/")
    token = (api_token or "").strip()
    if not base_url or not token:
        raise RuntimeError("Atur alamat server dan API token terlebih dahulu.")

    clean_text = " ".join((text or "").split()).strip()
    if not clean_text:
        raise RuntimeError("Teks untuk disintesis kosong.")

    resp = _post_with_ssl_fallback(
        f"{base_url}/speech/synthesize",
        json={"text": clean_text},
        headers={
            "X-API-Key": token,
            "Content-Type": "application/json",
            "Accept": "audio/wav",
        },
        timeout=REQUEST_TIMEOUT,
    )

    if resp.status_code >= 400:
        try:
            payload = resp.json()
            detail = payload.get("detail") if isinstance(payload, dict) else resp.text
        except Exception:
            detail = resp.text
        raise RuntimeError(str(detail or f"HTTP {resp.status_code}"))

    if not resp.content:
        raise RuntimeError("Server tidak mengembalikan audio WAV.")
    return resp.content


class VoiceModePanel(BoxLayout):
    """Voice mode: rekam suara, kirim ke /speech/transcribe, jawab lewat /chat + /speech/synthesize."""

    BUTTON_TEXT = {
        "idle": "BICARA",
        "listening": "SELESAI",
        "thinking": "MEMPROSES...",
        "speaking": "BERHENTI",
    }
    STATE_TEXT = {
        "idle": "Siap mendengarkan",
        "listening": "Mendengarkan...",
        "thinking": "CARGO sedang berpikir...",
        "speaking": "CARGO sedang berbicara",
    }

    def __init__(self, app, **kwargs):
        super().__init__(orientation="vertical", spacing=dp(10), **kwargs)
        self.app = app
        self.mode = "idle"
        self.audio_manager = None
        self.playback = None
        self._media_player = None
        self._play_poll_ev = None
        self._active_audio_path: str | None = None
        self._session = 0

        with self.canvas.before:
            Color(*C_BG)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        header = BoxLayout(size_hint_y=None, height=dp(44))
        back = TextButton("‹  Chat", size=(dp(76), dp(36)), radius=dp(18))
        back.bind(on_release=lambda *_: app.close_voice_mode())
        left = AnchorLayout(anchor_x="left", size_hint_x=None, width=dp(80))
        left.add_widget(back)
        header.add_widget(left)
        header.add_widget(Label(text="Voice Mode", font_size=sp(19),
                                bold=True, color=C_TEXT))
        header.add_widget(Widget(size_hint_x=None, width=dp(80)))
        self.add_widget(header)

        self.orb = VoiceOrb(on_tap=self.toggle_recording)
        self.add_widget(self.orb)

        self.state_label = Label(
            text=self.STATE_TEXT["idle"], font_size=sp(17), color=C_TEXT,
            size_hint_y=None, height=dp(28)
        )
        self.add_widget(self.state_label)

        self.caption = Label(
            font_size=sp(13), color=C_MUTED, halign="center", valign="top",
            size_hint_y=None, height=dp(62), max_lines=3,
            shorten=True, shorten_from="right", split_str=" "
        )
        self.caption.bind(size=lambda w, s: setattr(w, "text_size", s))
        self.add_widget(self.caption)

        self.talk_btn = TextButton(
            "BICARA", primary=True, size_hint=(1, None),
            size=(dp(100), dp(64)), radius=dp(32)
        )
        self.talk_btn.label.font_size = sp(17)
        self.talk_btn.bind(on_release=lambda *_: self.toggle_recording())
        self.add_widget(self.talk_btn)

        self.add_widget(Label(
            text="Geser ke kanan untuk kembali", font_size=sp(10.5),
            color=hexc("#5E7C6B"), size_hint_y=None, height=dp(22)
        ))
        self._set_mode("idle")

    def _sync_bg(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def on_touch_down(self, touch):
        super().on_touch_down(touch)
        return True

    def open(self):
        self.padding = [dp(24), self.app._safe_top + dp(6),
                        dp(24), self.app._safe_bottom]
        self.caption.text = "Tekan BICARA, ucapkan, lalu tekan SELESAI."
        self._set_mode("thinking" if self.app.busy else "idle")
        self.orb.start()
        self._play_intro()

    def _play_intro(self):
        self.orb.play_intro()
        items = (
            (self.state_label, 1.0),
            (self.caption, 1.0),
            (self.talk_btn, self.talk_btn.opacity),
        )
        for i, (widget, target) in enumerate(items):
            Animation.cancel_all(widget, "opacity")
            widget.opacity = 0
            (Animation(opacity=0, d=0.18 + i * 0.09)
             + Animation(opacity=target, d=0.25, t="out_quad")).start(widget)

    def _set_mode(self, mode, status=None):
        self.mode = mode
        self.orb.mode = mode
        self.state_label.text = status or self.STATE_TEXT[mode]
        self.talk_btn.label.text = self.BUTTON_TEXT[mode]
        self.talk_btn.disabled = mode == "thinking"
        Animation.cancel_all(self.talk_btn, "opacity")
        self.talk_btn.opacity = 0.45 if mode == "thinking" else 1

    def toggle_recording(self, *_):
        # abaikan ketukan saat panel sedang bergeser keluar
        if not self.app.voice_mode or self.mode == "thinking":
            return
        if self.mode == "listening":
            self._stop_recording()
        elif self.mode == "speaking":
            self._stop_playback()
            self._set_mode("idle")
        else:
            self._start_recording()

    def _has_mic_permission(self) -> bool:
        if platform != "android":
            return True
        try:
            perms = importlib.import_module("android.permissions")
            mic = perms.Permission.RECORD_AUDIO
            if perms.check_permission(mic):
                return True
            perms.request_permissions(
                [mic],
                lambda _p, grants: Clock.schedule_once(
                    lambda *_: self._on_mic_permission_result(bool(grants and all(grants))),
                    0,
                ),
            )
            return False
        except Exception:
            return True

    def _on_mic_permission_result(self, granted: bool):
        if not granted:
            self.caption.text = "Izin mikrofon ditolak."
            self._set_mode("idle", "Izin dibutuhkan")
            return
        self.caption.text = "Izin mikrofon aktif. Tekan BICARA untuk mulai."
        self._set_mode("idle")

    def _create_recorder(self):
        try:
            from core.voice.audio_manager import AudioManager

            return AudioManager()
        except ModuleNotFoundError:
            return _MobileAudioRecorder(self.app.user_data_dir)

    def _start_recording(self):
        if self.app.busy:
            self.app.toast("Tunggu CARGO selesai menjawab.")
            return
        if not self._has_mic_permission():
            self.caption.text = "Izinkan mikrofon terlebih dahulu."
            return
        try:
            manager = self._create_recorder()
            manager.start_recording()
        except Exception as exc:
            self._fail(str(exc))
            return
        self.audio_manager = manager
        self.caption.text = "Silakan bicara, tekan SELESAI bila sudah."
        self._set_mode("listening")

    def _stop_recording(self):
        manager, self.audio_manager = self.audio_manager, None
        if manager is None:
            self._set_mode("idle")
            return
        try:
            path = manager.stop_recording()
        except Exception as exc:
            self._fail(str(exc))
            return
        self.caption.text = ""
        self._set_mode("thinking", "Mengenali ucapan...")
        threading.Thread(
            target=self._transcribe, args=(path, self._session), daemon=True
        ).start()

    def _transcribe(self, path, session):
        try:
            text = _transcribe_via_server(self.app.server_url, self.app.api_token, path)
            Clock.schedule_once(lambda *_: self._send(text, session), 0)
        except Exception as exc:
            message = str(exc)
            Clock.schedule_once(
                lambda *_: session == self._session and self._fail(message), 0
            )
        finally:
            self._remove_audio_file(path)

    def _send(self, text, session):
        current = session == self._session
        if self.app.busy:
            if current:
                self._fail("CARGO masih menjawab pesan sebelumnya.")
            return
        if current:
            self.caption.text = "Kamu: " + text
            self._set_mode("thinking")
        self.app._dispatch(text, add_user=True)

    def _fail(self, message):
        self.caption.text = message
        self._set_mode("idle", "Gagal, coba lagi")

    @staticmethod
    def _clean_for_tts(answer: str) -> str:
        cleaned = re.sub(r"```[\s\S]*?```", " ", answer or "")
        cleaned = re.sub(r"[*`#_~]+", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def on_reply(self, answer, error):
        if self.mode == "listening":
            return
        plain = self._clean_for_tts(answer)
        if error or not plain:
            self._fail(plain or "Tidak ada respons.")
            return
        self.caption.text = plain
        self._set_mode("thinking", "Menyiapkan suara...")
        self.speak(plain)

    def speak(self, text):
        session = self._session

        def worker():
            try:
                data = _synthesize_via_server(
                    self.app.server_url, self.app.api_token, text
                )
                out_dir = Path(self.app.user_data_dir)
                out_dir.mkdir(parents=True, exist_ok=True)
                path = out_dir / f"cargo_voice_reply_{uuid.uuid4().hex}.wav"
                path.write_bytes(data)
                Clock.schedule_once(lambda *_: self._play(str(path), session), 0)
            except Exception as exc:
                message = "Suara gagal dibuat: " + str(exc)

                def show(*_):
                    if session == self._session:
                        self.caption.text = message
                        self.app.toast(message, error=True)
                        self._set_mode("idle")

                Clock.schedule_once(show, 0)

        threading.Thread(target=worker, daemon=True).start()

    def _play_android_mediaplayer(self, path: str, on_done) -> bool:
        if platform != "android":
            return False
        try:
            MediaPlayer = importlib.import_module("jnius").autoclass(
                "android.media.MediaPlayer"
            )
            mp = MediaPlayer()
            mp.setDataSource(path)
            mp.prepare()
            mp.start()
            self._media_player = mp

            def poll(_dt):
                if self._media_player is not mp:
                    return False
                try:
                    if not mp.isPlaying():
                        on_done()
                        return False
                except Exception:
                    on_done()
                    return False
                return True

            self._play_poll_ev = Clock.schedule_interval(poll, 0.2)
            return True
        except Exception:
            try:
                if self._media_player is not None:
                    self._media_player.release()
            except Exception:
                pass
            self._media_player = None
            return False

    def _play(self, path, session):
        if session != self._session:
            self._remove_audio_file(path)
            return
        self._stop_playback()
        self._active_audio_path = path

        def finished(*_):
            done_path = self._active_audio_path
            self._active_audio_path = None
            if self._play_poll_ev is not None:
                self._play_poll_ev.cancel()
                self._play_poll_ev = None
            if self._media_player is not None:
                try:
                    self._media_player.stop()
                except Exception:
                    pass
                try:
                    self._media_player.release()
                except Exception:
                    pass
                self._media_player = None
            if done_path:
                self._remove_audio_file(done_path)
            if session == self._session and self.mode == "speaking":
                self._set_mode("idle")

        sound = SoundLoader.load(path)
        if sound is not None:
            self.playback = sound
            sound.bind(on_stop=finished)
            self._set_mode("speaking")
            sound.play()
            return

        if self._play_android_mediaplayer(path, finished):
            self._set_mode("speaking")
            return

        self._remove_audio_file(path)
        self._active_audio_path = None
        self._set_mode("idle")
        self.app.toast("WAV tidak bisa diputar di perangkat ini.", error=True)

    def _stop_playback(self):
        if self._play_poll_ev is not None:
            self._play_poll_ev.cancel()
            self._play_poll_ev = None

        sound, self.playback = self.playback, None
        if sound is not None:
            try:
                sound.stop()
            except Exception:
                pass
            try:
                sound.unload()
            except Exception:
                pass

        mp, self._media_player = self._media_player, None
        if mp is not None:
            try:
                mp.stop()
            except Exception:
                pass
            try:
                mp.release()
            except Exception:
                pass

        if self._active_audio_path:
            self._remove_audio_file(self._active_audio_path)
            self._active_audio_path = None

    @staticmethod
    def _remove_audio_file(path):
        try:
            Path(path).unlink(missing_ok=True)
        except Exception:
            pass

    def cleanup(self):
        self._session += 1
        if self.audio_manager is not None:
            try:
                self.audio_manager.cancel_recording()
            except Exception:
                pass
            self.audio_manager = None
        self._stop_playback()
        self._set_mode("idle")


# ==========================================
# APLIKASI
# ==========================================

class CargoMobile(App):
    server_url = StringProperty(DEFAULT_SERVER_URL)
    api_token = StringProperty(DEFAULT_API_TOKEN)
    user_name = StringProperty("")
    user_id = StringProperty(DEFAULT_USER_ID)
    busy = BooleanProperty(False)
    voice_progress = NumericProperty(0.0)  # 0 = chat, 1 = voice

    VOICE_SLIDE_TIME = 0.42

    # ======================================
    # BUILD
    # ======================================

    def build(self):
        self.title = "C.A.R.G.O Mobile"

        if LOGO_FILE.exists():
            self.icon = str(LOGO_FILE)

        Window.clearcolor = C_BG
        Window.softinput_mode = "below_target"

        self._load_settings()

        self.messages = []
        self.rows = []
        self.pending = None
        self.empty = None
        self.splash_active = True
        self._modal = None
        self._toast = None
        self.selected_image = None
        self.history = HistoryStore(self.user_data_dir)
        self.chat_id = None

        self.root_fl = FloatLayout()
        self._swipe_start = None
        self.voice_mode = False
        self.voice_panel = None
        self.voice_edge = None
        self.bind(voice_progress=self._apply_voice_progress)
        self.root_fl.bind(on_touch_down=self._voice_touch_down, on_touch_up=self._voice_touch_up)

        main = BoxLayout(
            orientation="vertical", pos_hint={"x": 0, "y": 0}
        )
        self.main_layout = main
        self._safe_top = dp(24)
        self._safe_bottom = dp(48)
        self._apply_safe_area()
        Clock.schedule_once(lambda *_: self._read_android_system_bars(), 0.25)
        Clock.schedule_once(lambda *_: self._request_notification_permission(), 0.6)
        self.header = self._build_header()
        main.add_widget(self.header)

        self.chat_area = FloatLayout()
        self.chat_area.add_widget(
            ParticleLayer(
                count=9, alpha=0.4, blobs=True,
                pos_hint={"x": 0, "y": 0}
            )
        )

        self.chat_scroll = ScrollView(
            do_scroll_x=False, bar_width=dp(3),
            pos_hint={"x": 0, "y": 0},
            bar_color=hexc("#22E27A", 0.5),
            bar_inactive_color=hexc("#22E27A", 0.15)
        )
        self.messages_box = BoxLayout(
            orientation="vertical", size_hint_y=None,
            spacing=responsive(16),
            padding=[responsive(14), responsive(12), responsive(14), responsive(14)]
        )
        self.messages_box.bind(
            minimum_height=self.messages_box.setter("height")
        )
        self.chat_scroll.add_widget(self.messages_box)
        self.chat_area.add_widget(self.chat_scroll)

        self.chat_area.bind(height=self._toggle_empty_for_height)

        main.add_widget(self.chat_area)
        main.add_widget(self._build_composer())

        self.root_fl.add_widget(main)

        self._show_empty()

        self.splash = Splash(
            on_reveal=self._on_splash_reveal, on_done=self._on_splash_done,
            pos_hint={"x": 0, "y": 0}
        )
        self.root_fl.add_widget(self.splash)

        Window.bind(on_keyboard=self._on_keyboard)
        Window.bind(on_resize=self._on_window_resize)

        Clock.schedule_once(lambda *_: self.check_server(), 0.4)

        return self.root_fl

    def _voice_touch_down(self, widget, touch):
        if touch.is_mouse_scrolling: return False
        touch.ud['cargo_swipe_start'] = touch.pos
        return False

    def _voice_touch_up(self, widget, touch):
        start = touch.ud.get('cargo_swipe_start')
        if not start: return False
        dx = touch.x - start[0];
        dy = touch.y - start[1]
        if abs(dx) > dp(110) and abs(dx) > abs(dy) * 1.35:
            if dx < 0 and not self.voice_mode:
                self.open_voice_mode()
            elif dx > 0 and self.voice_mode:
                self.close_voice_mode()
        return False

    def open_voice_mode(self):
        if self.voice_mode:
            return
        self.voice_mode = True
        self.input.focus = False  # tutup keyboard

        if self.voice_panel is None:
            self.voice_panel = VoiceModePanel(self)
        if self.voice_panel.parent is None:
            self.voice_panel.size_hint = (1, 1)
            self.voice_panel.pos_hint = {"x": 1.0 - self.voice_progress, "y": 0}
            self.root_fl.add_widget(self.voice_panel)

        self.voice_panel.open()
        self._animate_voice(1.0)

    def close_voice_mode(self):
        if not self.voice_mode:
            return
        self.voice_mode = False
        self.voice_panel.cleanup()
        self._animate_voice(0.0)

    def _animate_voice(self, target):
        # bisa dibalik di tengah jalan: lanjut dari posisi saat ini
        Animation.cancel_all(self, "voice_progress")

        if self.voice_edge is None:
            self.voice_edge = TransitionEdge()
        if self.voice_edge.parent is None:
            self.root_fl.add_widget(self.voice_edge)
        self.voice_edge.update(self.voice_progress)

        duration = self.VOICE_SLIDE_TIME * max(
            0.35, abs(target - self.voice_progress)
        )
        anim = Animation(voice_progress=target, d=duration, t="out_cubic")
        anim.bind(on_complete=self._on_voice_transition_done)
        anim.start(self)

    def _apply_voice_progress(self, _app, progress):
        if self.voice_panel is not None:
            self.voice_panel.pos_hint = {"x": 1.0 - progress, "y": 0}
        # efek parallax: chat ikut bergeser pelan dan meredup
        self.main_layout.pos_hint = {"x": -0.28 * progress, "y": 0}
        self.main_layout.opacity = 1.0 - 0.6 * progress
        if self.voice_edge is not None:
            self.voice_edge.update(progress)

    def _on_voice_transition_done(self, *_):
        if self.voice_edge is not None and self.voice_edge.parent:
            self.root_fl.remove_widget(self.voice_edge)

        if not self.voice_mode and self.voice_panel is not None:
            self.voice_panel.orb.stop()
            if self.voice_panel.parent:
                self.root_fl.remove_widget(self.voice_panel)

    def on_pause(self):
        return True

    def _request_notification_permission(self):
        if platform != "android":
            return
        try:
            perms_mod = importlib.import_module("android.permissions")
            Permission = perms_mod.Permission
            request_permissions = perms_mod.request_permissions
            post_notif = getattr(Permission, "POST_NOTIFICATIONS", None)
            if post_notif is not None:
                request_permissions([post_notif])
        except Exception:
            pass

    def notify(self, title: str, message: str, notif_id: int = 1001):
        sent = push_android_notification(title, message, notif_id=notif_id)
        if not sent:
            self.toast(f"{title}: {message}")

    def _apply_safe_area(self):
        if not hasattr(self, "main_layout"):
            return
        self.main_layout.padding = [0, self._safe_bottom, 0, self._safe_top]

    def _read_android_system_bars(self, *_):
        try:
            autoclass = importlib.import_module("jnius").autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            activity = PythonActivity.mActivity
            resources = activity.getResources()
            density = max(float(Metrics.density), 0.1)

            def system_bar_dp(resource_name, fallback):
                resource_id = resources.getIdentifier(
                    resource_name, "dimen", "android"
                )
                if resource_id:
                    pixels = resources.getDimensionPixelSize(resource_id)
                    if pixels > 0:
                        return pixels / density
                return fallback

            self._safe_top = dp(system_bar_dp("status_bar_height", 24))
            nav_dp = system_bar_dp("navigation_bar_height", 36)
            self._safe_bottom = dp(max(nav_dp, 32)) + EXTRA_BOTTOM_GAP
            self._apply_safe_area()
        except Exception:
            self._safe_top = dp(24)
            self._safe_bottom = dp(48)
            self._apply_safe_area()

    # ----- header -----

    def _build_header(self):
        header = BoxLayout(
            size_hint_y=None, height=responsive(58), spacing=responsive(6),
            padding=[responsive(10), responsive(4), responsive(6), responsive(4)]
        )

        with header.canvas.before:
            Color(*C_BG)
            bg = Rectangle(pos=header.pos, size=header.size)
            Color(*C_BORDER)
            line = Line(points=[0, 0, 0, 0], width=dp(1))

        def sync(*_):
            bg.pos = header.pos
            bg.size = header.size
            line.points = [
                header.x, header.y, header.right, header.y
            ]

        header.bind(pos=sync, size=sync)

        logo = AnimatedLogo(
            logo_size=responsive(30), pad=responsive(8), glow=0.9, fps=20
        )
        brand = Label(
            text="C.A.R.G.O", bold=True, font_size=sp(17),
            color=C_TEXT, halign="left", valign="middle",
            size_hint_x=None, width=responsive(104)
        )
        brand.bind(size=lambda w, s: setattr(w, "text_size", s))

        self.status_pill = Panel(
            size_hint=(None, None), height=dp(28), radius=dp(14),
            bg=hexc("#1F1A0C"), padding=[dp(4), 0, dp(12), 0], spacing=0
        )
        self.status_dot = PulseDot(C_WARN, True)
        self.status_label = Label(
            text="CONNECTING", font_size=sp(10.5), bold=True,
            color=C_WARN
        )
        self.status_label.bind(
            texture_size=lambda *_: self._fit_pill()
        )
        self.status_pill.add_widget(self.status_dot)
        self.status_pill.add_widget(self.status_label)
        self._fit_pill()

        pill_wrap = AnchorLayout(anchor_x="right", anchor_y="center")
        pill_wrap.add_widget(self.status_pill)

        self.radial_menu = menu = RadialMenuButton(
            items=[
                ("vision", "Vision Tech", self.open_vision_tech),
                ("new", "Obrolan baru", self.new_chat),
                ("history", "Riwayat percakapan", self.open_history),
                ("signal", "Periksa koneksi", self.check_server),
                ("settings", "Pengaturan", self.open_settings),
            ],
            host=self.root_fl,
            on_hint=self.toast,
        )

        header.add_widget(logo)
        header.add_widget(brand)
        header.add_widget(pill_wrap)
        header.add_widget(menu)

        return header

    def _fit_pill(self):
        self.status_pill.width = (
                self.status_dot.width + self.status_label.texture_size[0] + dp(22)
        )

    # ----- composer + preview gambar + vision tech -----

    def _build_composer(self):
        outer = BoxLayout(
            orientation="vertical",
            size_hint_y=None, height=responsive(74),
            padding=[responsive(12), responsive(6), responsive(12), responsive(12)],
            spacing=dp(6),
        )

        # Panel preview gambar kecil sebelum dikirim (bisa diklik untuk perbesar)
        self.preview_panel = Panel(
            orientation="horizontal",
            size_hint_y=None, height=0, opacity=0,
            radius=dp(20), bg=hexc("#0B1A12"), border=hexc("#22E27A", 0.45),
            padding=[dp(8), dp(8), dp(12), dp(8)], spacing=dp(10)
        )

        self.preview_img = RoundedImage(
             size=(dp(64), dp(64)), radius=dp(14)
        )
        # Ketuk gambar kecil -> buka gambar penuh
        self.preview_img.bind(
            on_release=lambda *_: (
                show_image_viewer(self.selected_image["path"])
                if self.selected_image and self.selected_image.get("path")
                else None
            )
        )

        info = BoxLayout(orientation="vertical", padding=[0, dp(2)], spacing=dp(2))
        tag = _line_label(
            "• GAMBAR SIAP DIKIRIM (KETUK UTK LIHAT)",
            sp(9.5), C_GREEN, dp(16), bold=True
        )
        self.preview_name = _line_label("", sp(13), C_TEXT, dp(20), bold=True)
        self.preview_hint = _line_label("", sp(10.5), C_MUTED, dp(16))
        for widget in (tag, self.preview_name, self.preview_hint):
            info.add_widget(widget)

        remove_wrap = AnchorLayout(
            anchor_x="right", anchor_y="center",
            size_hint_x=None, width=dp(28)
        )
        self.preview_remove_btn = CloseBadgeButton()
        self.preview_remove_btn.bind(on_release=lambda *_: self.clear_selected_image())
        remove_wrap.add_widget(self.preview_remove_btn)

        self.preview_panel.add_widget(self.preview_img)
        self.preview_panel.add_widget(info)
        self.preview_panel.add_widget(remove_wrap)

        self.composer = Panel(
            size_hint_y=None, height=responsive(56),
            radius=dp(26), bg=C_SURFACE, border=C_BORDER,
            border_w=dp(1.2), padding=[responsive(6), 0, responsive(6), 0],
            spacing=dp(4)
        )

        attach_wrap = AnchorLayout(
            anchor_y="bottom", size_hint_x=None, width=responsive(84),
            padding=[responsive(2), 0, 0, responsive(7)]
        )
        left_btns = BoxLayout(
            spacing=dp(4), size_hint=(None, None),
            size=(responsive(82), responsive(40))
        )
        self.attach_btn = AttachImageButton(button_size=responsive(40))
        self.attach_btn.bind(on_release=lambda *_: self.pick_image())

        self.vision_btn = VisionCameraButton(button_size=responsive(40))
        self.vision_btn.bind(on_release=lambda *_: self.open_vision_tech())

        left_btns.add_widget(self.attach_btn)
        left_btns.add_widget(self.vision_btn)
        attach_wrap.add_widget(left_btns)

        self.input = TextInput(
            hint_text="Tanya CARGO...",
            multiline=True, background_normal="", background_active="",
            background_color=[0, 0, 0, 0], foreground_color=C_TEXT,
            hint_text_color=hexc("#5E7C6B"), cursor_color=C_GREEN,
            selection_color=hexc("#22E27A", 0.35),
            padding=[responsive(6), responsive(15), responsive(6), responsive(12)],
            font_size=sp(15),
            cursor_blink=True,
        )
        self.input.bind(
            text=self._on_input_changed,
            focus=self._on_input_focus,
            minimum_height=self._fit_composer
        )

        send_wrap = AnchorLayout(
            anchor_y="bottom", size_hint_x=None, width=responsive(48),
            padding=[0, 0, responsive(2), responsive(6)]
        )
        self.send_btn = SendButton(button_size=responsive(42))
        self.send_btn.bind(on_release=lambda *_: self.send_message())
        send_wrap.add_widget(self.send_btn)

        self.composer.add_widget(attach_wrap)
        self.composer.add_widget(self.input)
        self.composer.add_widget(send_wrap)

        outer.add_widget(self.preview_panel)
        outer.add_widget(self.composer)

        self._composer_outer = outer
        Clock.schedule_once(lambda *_: self._fit_composer(), 0)
        return outer

    def open_vision_tech(self):
        modal = VisionTechModal(self)
        self._open_modal(modal)

    def _fit_composer(self, *_):
        available_cap = max(dp(88), Window.height * 0.24)
        max_input_height = min(responsive(150), available_cap)
        inner = max(responsive(54), min(self.input.minimum_height + responsive(4), max_input_height))
        self.composer.height = inner

        preview_h = (dp(84) + dp(6)) if self.selected_image is not None else 0
        self._composer_outer.height = inner + preview_h + responsive(18)

    def _on_input_changed(self, *_):
        has_content = bool(self.input.text.strip()) or (self.selected_image is not None)
        self.send_btn.ready = has_content and not self.busy

    def _on_input_focus(self, _widget, focused):
        Animation(
            border=hexc("#22E27A", 0.55) if focused else C_BORDER,
            d=0.3, t="out_cubic"
        ).start(self.composer)

        if focused:
            Clock.schedule_once(lambda *_: self._scroll_bottom(), 0.18)

    def _on_window_resize(self, _window, width, height):
        if not hasattr(self, "main_layout"):
            return

        if hasattr(self, "header"):
            self.header.height = responsive(58)
        self._apply_safe_area()

        if hasattr(self, "input") and hasattr(self, "_composer_outer"):
            self._fit_composer()

        if hasattr(self, "chat_area"):
            self._toggle_empty_for_height()

        if hasattr(self, "input") and self.input.focus:
            Clock.schedule_once(lambda *_: self._scroll_bottom(), 0.12)

    # ======================================
    # PEMILIH GAMBAR
    # ======================================

    def pick_image(self):
        if self.busy:
            self.toast("Tunggu CARGO selesai menjawab.")
            return

        if platform == "android":
            try:
                perms_mod = importlib.import_module("android.permissions")
                Permission = perms_mod.Permission
                request_permissions = perms_mod.request_permissions
                request_permissions([
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.READ_MEDIA_IMAGES,
                ])
            except Exception:
                pass

            if _android_start_image_picker(self._on_image_selected):
                return

        self._open_file_chooser_modal()

    def _open_file_chooser_modal(self):
        panel = Panel(
            orientation="vertical", spacing=dp(10),
            padding=dp(16), radius=dp(20),
            bg=C_SURFACE, border=C_BORDER
        )

        title = Label(
            text="Pilih Gambar", font_size=sp(17), bold=True, color=C_TEXT,
            size_hint_y=None, height=dp(28), halign="left"
        )
        title.bind(size=lambda w, s: setattr(w, "text_size", s))

        start_dir = str(Path.home())
        if platform == "android":
            for candidate in ("/sdcard/DCIM", "/sdcard/Pictures", "/sdcard"):
                if Path(candidate).exists():
                    start_dir = candidate
                    break

        chooser = FileChooserIconView(
            path=start_dir,
            filters=list(IMAGE_EXTS),
            dirselect=False,
        )

        actions = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(10))
        cancel = TextButton("Batal", size_hint=(1, 1))
        select = TextButton("Pilih", primary=True, size_hint=(1, 1))
        actions.add_widget(cancel)
        actions.add_widget(select)

        panel.add_widget(title)
        panel.add_widget(chooser)
        panel.add_widget(actions)

        modal = ModalView(
            size_hint=(0.94, 0.78),
            background="", background_color=[0, 0, 0, 0],
            overlay_color=[0, 0, 0, 0.65]
        )
        modal.add_widget(panel)

        def do_select(*_):
            if not chooser.selection:
                self.toast("Ketuk gambar terlebih dahulu.", error=True)
                return
            chosen = chooser.selection[0]
            modal.dismiss()
            self._on_image_selected(chosen)

        select.bind(on_release=do_select)
        cancel.bind(on_release=lambda *_: modal.dismiss())

        self._open_modal(modal)

    def _on_image_selected(self, path: str):
        try:
            encoded = encode_image_file(path)
        except OSError as exc:
            self.toast(f"Tidak bisa membuka gambar: {exc}", error=True)
            return

        self.selected_image = encoded
        self.preview_img.source = encoded["path"]
        self.preview_img.reload()
        self.preview_name.text = encoded["name"]
        self.attach_btn.active = True

        self.preview_panel.height = dp(84)
        file_path = Path(path)
        size_kb = file_path.stat().st_size / 1024
        size_str = f"{size_kb / 1024:.1f} MB" if size_kb >= 1024 else f"{size_kb:.0f} KB"
        ext_str = file_path.suffix[1:].upper() or "IMG"
        self.preview_hint.text = f"{ext_str}  •  {size_str}"

        Animation(opacity=1, d=0.22, t="out_cubic").start(self.preview_panel)

        self._fit_composer()
        self._on_input_changed()
        self.toast("Gambar siap dikirim")

    def clear_selected_image(self):
        self.selected_image = None
        self.attach_btn.active = False
        if hasattr(self, "preview_panel"):
            self.preview_panel.opacity = 0
            self.preview_panel.height = 0
        if hasattr(self, "preview_img"):
            self.preview_img.source = ""
        self._fit_composer()
        self._on_input_changed()

    # ======================================
    # SPLASH & TAMPILAN AWAL
    # ======================================

    def _on_splash_reveal(self):
        self.splash_active = False

        if self.empty is not None:
            self.empty.play(0.15)

    def _on_splash_done(self):
        title, message = greeting_by_hour(self.user_name)
        Clock.schedule_once(lambda *_: self.notify(title, message, notif_id=1001), 0.35)

    def _show_empty(self):
        if self.empty is not None and self.empty.parent:
            stop_animations(self.empty)
            self.chat_area.remove_widget(self.empty)

        self.empty = EmptyState(
            self.user_name or "Pengguna", self._use_suggestion,
            pos_hint={"x": 0, "y": 0}
        )
        self.chat_area.add_widget(self.empty)

        self._toggle_empty_for_height()

        if not self.splash_active:
            self.empty.play(0.05)

    def _hide_empty(self):
        if self.empty is None:
            return

        empty = self.empty
        self.empty = None

        def remove(*_):
            stop_animations(empty)

            if empty.parent:
                empty.parent.remove_widget(empty)

        fade = Animation(opacity=0, d=0.25)
        fade.bind(on_complete=remove)
        fade.start(empty)

    def _toggle_empty_for_height(self, *_):
        if self.empty is not None:
            small = self.chat_area.height < dp(440)
            self.empty.disabled = small
            self.empty.opacity = 0 if small else 1

    def _use_suggestion(self, text):
        self.input.text = text
        self.input.focus = True
        Clock.schedule_once(
            lambda *_: setattr(self.input, "cursor", (len(text), 0)), 0.05
        )

    # ======================================
    # PENGATURAN
    # ======================================

    def _settings_path(self):
        return Path(self.user_data_dir) / "settings.json"

    def _load_settings(self):
        try:
            data = json.loads(
                self._settings_path().read_text(encoding="utf-8")
            )
            self.server_url = data.get("server_url", "")
            self.api_token = data.get("api_token") or DEFAULT_API_TOKEN
            self.user_name = data.get("user_name", "")
            self.user_id = data.get("user_id") or DEFAULT_USER_ID
        except (OSError, ValueError, TypeError):
            pass

    def _save_settings(self):
        path = self._settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "server_url": normalize_server_url(self.server_url),
            "api_token": self.api_token.strip(),
            "user_name": self.user_name,
            "user_id": self.user_id
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    def _open_modal(self, modal):
        if self._modal is not None:
            self._modal.dismiss()

        self._modal = modal
        modal.bind(on_dismiss=lambda m: (
            setattr(self, "_modal", None) if self._modal is m else None
        ))
        modal.open()

    def _field(self, caption, text, hint, password=False, readonly=False):
        block = BoxLayout(
            orientation="vertical", size_hint_y=None, height=dp(72),
            spacing=dp(4)
        )

        label = Label(
            text=caption, size_hint_y=None, height=dp(18),
            font_size=sp(11.5), color=C_MUTED, halign="left"
        )
        label.bind(size=lambda w, s: setattr(w, "text_size", s))

        holder = Panel(
            size_hint_y=None, height=dp(46), radius=dp(10),
            bg=hexc("#040706"), border=C_BORDER
        )

        field = TextInput(
            text=text,
            hint_text=hint,
            multiline=False,
            password=password,
            readonly=readonly,
            disabled=False,
            background_normal="",
            background_active="",
            background_color=[0, 0, 0, 0],
            foreground_color=C_TEXT,
            hint_text_color=hexc("#5E7C6B"),
            cursor_color=C_GREEN,
            padding=[dp(12), dp(13), dp(12), dp(8)],
            font_size=sp(14),
            write_tab=False
        )

        field.bind(
            focus=lambda _w, f: Animation(
                border=C_GREEN if f else C_BORDER, d=0.25
            ).start(holder)
        )

        holder.add_widget(field)
        block.add_widget(label)
        block.add_widget(holder)

        return block, field

    def open_settings(self):
        panel = Panel(
            orientation="vertical", spacing=dp(10),
            padding=dp(18), radius=dp(20),
            bg=C_SURFACE, border=C_BORDER
        )

        title = Label(
            text="Pengaturan", font_size=sp(19), bold=True, color=C_TEXT,
            size_hint_y=None, height=dp(30), halign="left"
        )
        title.bind(size=lambda w, s: setattr(w, "text_size", s))

        hint = Label(
            text="Hubungkan aplikasi dengan server CARGO di laptop.",
            size_hint_y=None, height=dp(32), font_size=sp(12),
            color=C_MUTED, halign="left", valign="top"
        )
        hint.bind(size=lambda w, s: setattr(w, "text_size", s))

        name_block, name_input = self._field(
            "Nama panggilan", self.user_name, "Contoh: Raffi"
        )
        url_block, url_input = self._field(
            "Alamat server", self.server_url,
            f"URL SERVER:{DEFAULT_PORT}", password=False, readonly=True
        )
        token_block, token_input = self._field(
            "API token", self.api_token, "Masukkan API token", password=True, readonly=True
        )

        actions = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
        cancel = TextButton("Batal", size_hint=(1, 1))
        save = TextButton("Simpan", primary=True, size_hint=(1, 1))
        actions.add_widget(cancel)
        actions.add_widget(save)

        for widget in (
                title, hint, name_block, url_block, token_block, actions
        ):
            panel.add_widget(widget)

        panel.add_widget(Widget())

        modal = ModalView(
            size_hint=(0.92, None), height=min(dp(430), Window.height * 0.84),
            background="", background_color=[0, 0, 0, 0],
            overlay_color=[0, 0, 0, 0.62]
        )
        panel.pos_hint = {"x": 0, "y": 0}
        panel.size_hint_y = None
        panel.height = dp(430)

        settings_scroll = ScrollView(
            do_scroll_x=False, bar_width=dp(3),
            bar_color=hexc("#22E27A", 0.5),
            bar_inactive_color=hexc("#22E27A", 0.15)
        )
        settings_scroll.add_widget(panel)
        modal.add_widget(settings_scroll)

        def do_save(*_):
            try:
                url = normalize_server_url(url_input.text)
            except ValueError as error:
                self.toast(str(error), error=True)
                return

            token = token_input.text.strip()

            if not token:
                self.toast("API token tidak boleh kosong.", error=True)
                return

            self.server_url = url
            self.api_token = token
            self.user_name = name_input.text.strip()

            self._save_settings()
            modal.dismiss()
            self.check_server()

            if self.empty is not None and not self.messages:
                self._show_empty()

        save.bind(on_release=do_save)
        cancel.bind(on_release=lambda *_: modal.dismiss())

        self._open_modal(modal)

    def open_menu(self):
        panel = Panel(
            orientation="vertical", spacing=dp(2), padding=dp(8),
            radius=dp(16), bg=C_SURFACE, border=C_BORDER
        )

        modal = ModalView(
            size_hint=(None, None), size=(dp(220), dp(8 * 2 + 5 * 48 + 4 * 2)),
            pos_hint={"right": 0.97, "top": 0.93},
            background="", background_color=[0, 0, 0, 0],
            overlay_color=[0, 0, 0, 0.35]
        )

        for label, action in (
                ("Vision Tech", self.open_vision_tech),
                ("Obrolan baru", self.new_chat),
                ("Riwayat percakapan", self.open_history),
                ("Periksa koneksi", self.check_server),
                ("Pengaturan", self.open_settings),
        ):
            item = MenuItem(text=label)

            def run(_w, fn=action):
                modal.dismiss()
                Clock.schedule_once(lambda *_: fn(), 0.12)

            item.bind(on_release=run)
            panel.add_widget(item)

        panel.pos_hint = {"x": 0, "y": 0}
        modal.add_widget(panel)
        self._open_modal(modal)

    def toast(self, message, error=False):
        if self._toast is not None and self._toast.parent:
            self.root_fl.remove_widget(self._toast)

        label = Label(
            text=message, font_size=sp(13),
            color=C_ERR if error else C_TEXT
        )
        label.texture_update()

        pill = Panel(
            size_hint=(None, None),
            size=(label.texture_size[0] + dp(36), dp(40)),
            radius=dp(20), bg=C_SURFACE2,
            border=hexc("#FF6B6B", 0.6) if error else C_BORDER,
            pos_hint={"center_x": 0.5, "y": 0.18}, opacity=0
        )
        pill.add_widget(label)

        self._toast = pill
        self.root_fl.add_widget(pill)

        (
                Animation(opacity=1, d=0.25)
                + Animation(opacity=1, d=1.8)
                + Animation(opacity=0, d=0.35)
        ).start(pill)

        Clock.schedule_once(
            lambda *_: pill.parent and pill.parent.remove_widget(pill), 2.5
        )

    def _on_keyboard(self, _window, key, *_args):
        if key == 27:
            if self.radial_menu.overlay:
                self.radial_menu.close()
                return True
            if self.splash_active:
                self.splash.finish()
                return True

            if self._modal is not None:
                self._modal.dismiss()
                return True

            if self.voice_mode:
                self.close_voice_mode()
                return True

        return False

    # ======================================
    # SERVER
    # ======================================

    def set_status(self, state):
        presets = {
            "online": ("ONLINE", C_GREEN, hexc("#0A2315"), True),
            "offline": ("OFFLINE", C_ERR, hexc("#2A1111"), False),
            "connecting": ("CONNECTING", C_WARN, hexc("#1F1A0C"), True),
            "busy": ("MEMPROSES", C_GREEN_SOFT, hexc("#0A2315"), True),
        }

        text, color, bg, pulse = presets[state]

        self.status_label.text = text
        self.status_label.color = color
        self.status_pill.bg = bg
        self.status_dot.set_state(color, pulse)

    def check_server(self, *_):
        if not self.server_url:
            self.set_status("offline")
            return

        self.set_status("connecting")

        def worker():
            try:
                response = requests.get(
                    self.server_url + "/health",
                    headers={"X-API-Key": self.api_token},
                    timeout=6
                )
                response.raise_for_status()
                status = str(response.json().get("status", "")).lower()
                online = status in ("online", "ok", "healthy")
            except (requests.RequestException, ValueError):
                online = False

            Clock.schedule_once(
                lambda *_: self.set_status("online" if online else "offline"), 0
            )

        threading.Thread(target=worker, daemon=True).start()

    # ======================================
    # CHAT
    # ======================================

    def _add_row(self, widget):
        row = Row(widget)
        self.messages_box.add_widget(row)
        self.rows.append(row)
        self._scroll_bottom()
        return row

    def _scroll_bottom(self, force=True):
        def go(*_):
            self.chat_scroll.scroll_y = 0

        Clock.schedule_once(go, 0.06)

    def _follow(self):
        if self.chat_scroll.scroll_y < 0.12:
            self._scroll_bottom()

    def send_message(self):
        message = self.input.text.strip()
        image = self.selected_image

        if (not message and image is None) or self.busy:
            return

        if not self.server_url or not self.api_token:
            self.toast("Atur alamat server terlebih dahulu.", error=True)
            self.open_settings()
            return

        self.input.text = ""
        self.clear_selected_image()
        self._dispatch(message, image=image, add_user=True)

    def _dispatch(self, message, image=None, add_user=True):
        if add_user:
            if not self.messages:
                self._hide_empty()

            self.messages.append({
                "role": "user",
                "text": message,
                "image": image,
                "error": False
            })
            self._save_chat()
            self._add_row(
                UserBubble(
                    text=message,
                    image_path=image["path"] if image else None
                )
            )

        self.busy = True
        self.send_btn.ready = False
        self.set_status("busy")

        bubble = AssistantBubble(
            on_regenerate=self.regenerate, on_grow=self._follow
        )
        bubble.set_thinking()
        self.pending = bubble

        Clock.schedule_once(lambda *_: self._add_row(bubble), 0.2)

        payload = {
            "message": message,
            "user_id": self.user_id,
            "user_name": self.user_name or "Pengguna"
        }
        if image is not None:
            payload["image_base64"] = image["b64"]
            payload["image_name"] = image["name"]
            payload["image_mime"] = image["mime"]

        threading.Thread(
            target=self._request, args=(payload,), daemon=True
        ).start()

    def _request(self, payload):
        error = False

        try:
            response = requests.post(
                self.server_url + "/chat",
                json=payload,
                headers={
                    "X-API-Key": self.api_token,
                    "Accept": "application/json"
                },
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            data = response.json()

            if not isinstance(data, dict):
                raise ValueError("Format respons server tidak valid.")

            if data.get("success", True) and data.get("response"):
                answer = str(data["response"])
            else:
                answer = str(data.get("detail", "Tidak ada respons."))
                error = True

        except requests.HTTPError as exc:
            try:
                answer = str(exc.response.json().get("detail", exc))
            except Exception:
                answer = f"Server menolak permintaan: {exc}"
            error = True
        except requests.Timeout:
            answer = "CARGO membutuhkan waktu terlalu lama untuk menjawab."
            error = True
        except requests.ConnectionError:
            answer = (
                "Tidak dapat terhubung ke CARGO Server.\n"
                "Periksa alamat server, jaringan, dan firewall."
            )
            error = True
        except (requests.RequestException, ValueError) as exc:
            answer = f"Terjadi kesalahan: {exc}"
            error = True

        Clock.schedule_once(lambda *_: self._finish(answer, error), 0)

    def _finish(self, answer, error):
        bubble = self.pending
        self.pending = None
        self.busy = False

        self.messages.append(
            {"role": "assistant", "text": answer, "error": error}
        )
        self._save_chat()

        self.set_status("offline" if error and "terhubung" in answer else "online")
        self._on_input_changed()

        if bubble is not None:
            bubble.set_answer(answer, error, animate=True)
            self._scroll_bottom()

        if self.voice_mode and self.voice_panel:
            self.voice_panel.on_reply(answer, error)

    def regenerate(self):
        if self.busy or not self.messages:
            return

        if self.messages[-1]["role"] == "assistant":
            self.messages.pop()

            if self.rows:
                row = self.rows.pop()
                self.messages_box.remove_widget(row)

        last_user = next(
            (m for m in reversed(self.messages) if m["role"] == "user"), None
        )

        if last_user is None:
            return

        self._dispatch(
            last_user["text"],
            image=last_user.get("image"),
            add_user=False
        )

    def new_chat(self):
        if self.busy:
            self.toast("Tunggu CARGO selesai menjawab.")
            return

        self._reset_chat_view()
        self._show_empty()

    def _reset_chat_view(self):
        self.chat_id = None
        self.messages.clear()
        self.rows.clear()
        stop_animations(self.messages_box)
        self.messages_box.clear_widgets()
        self.pending = None
        self.clear_selected_image()

    # ======================================
    # RIWAYAT
    # ======================================

    def _save_chat(self):
        try:
            self.chat_id = self.history.save(self.chat_id, self.messages)
        except (OSError, ValueError) as exc:
            self.toast(f"Riwayat gagal disimpan: {exc}", error=True)

    def open_history(self):
        self._open_modal(HistoryModal(self))

    def delete_chat(self, chat_id):
        # percakapan yang sedang dijawab tidak boleh dihapus
        if self.busy and chat_id == self.chat_id:
            self.toast("Tunggu CARGO selesai menjawab.")
            return
        try:
            self.history.delete(chat_id)
        except OSError as exc:
            self.toast(f"Gagal menghapus: {exc}", error=True)
            return
        if chat_id == self.chat_id:
            self._reset_chat_view()
            self._show_empty()

    def open_chat(self, chat_id) -> bool:
        if self.busy:
            self.toast("Tunggu CARGO selesai menjawab.")
            return False

        chat = self.history.get(chat_id)
        if chat is None:
            return False

        self._reset_chat_view()
        self._hide_empty()
        self.chat_id = chat_id

        for saved in chat["messages"]:
            image = None
            if saved.get("image"):
                try:
                    image = encode_image_file(saved["image"])
                    image["saved"] = saved["image"]
                except OSError:
                    pass
            self.messages.append({**saved, "image": image})

            if saved["role"] == "user":
                self._add_row(UserBubble(
                    text=saved["text"],
                    image_path=image["path"] if image else None
                ))
            else:
                self._add_saved_answer(saved["text"], saved.get("error", False))

        # aplikasi tertutup sebelum dijawab: sediakan tombol Ulang
        if self.messages[-1]["role"] == "user":
            note = "Jawaban belum diterima. Tekan Ulang untuk mencoba lagi."
            self.messages.append({"role": "assistant", "text": note, "error": True})
            self._add_saved_answer(note, True)

        self._scroll_bottom()
        return True

    def _add_saved_answer(self, text, error):
        bubble = AssistantBubble(
            on_regenerate=self.regenerate, on_grow=lambda: None
        )
        bubble.set_answer(text, error, animate=False)
        bubble.on_grow = self._follow
        self._add_row(bubble)


if __name__ == "__main__":
    CargoMobile().run()