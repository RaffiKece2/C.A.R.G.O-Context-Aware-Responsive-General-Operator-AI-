"""C.A.R.G.O Mobile - klien Android (Kivy) bertema hijau-hitam.

Tampilannya mengikuti C.A.R.G.O Desktop: intro logo beranimasi, latar
partikel, gelembung chat, indikator berpikir, dan jawaban yang diketik.
Letakkan logo.png satu folder dengan file ini.
"""
from __future__ import annotations

import json
import math
import random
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
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.properties import (
    BooleanProperty, ListProperty, NumericProperty, StringProperty
)
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex

# ==========================================
# KONFIGURASI
# ==========================================

DEFAULT_PORT = 8001
DEFAULT_API_TOKEN = "C.A.R.G.Obyraffi"
DEFAULT_USER_ID = "USER-001"
REQUEST_TIMEOUT = (8, 300)
DEFAULT_SERVER_URL = "https://commorant-womanishly-aliana.ngrok-free.dev"

BASE_DIR = Path(__file__).resolve().parent
LOGO_FILE = BASE_DIR / "icon.ico"


# ==========================================
# WARNA (hijau - hitam)
# ==========================================

def hexc(value: str, alpha: float = 1.0) -> list:
    r, g, b, _ = get_color_from_hex(value)
    return [r, g, b, alpha]


GREEN_RGB = (0.133, 0.886, 0.478)          # #22E27A

C_BG = hexc("#040706")
C_SURFACE = hexc("#0B140F")
C_SURFACE2 = hexc("#10201A")
C_BORDER = hexc("#1B3A28")
C_GREEN = hexc("#22E27A")
C_GREEN_SOFT = hexc("#7DFFB0")
C_GREEN_DARK = hexc("#0F6B3A")
C_TEXT = hexc("#E4F3E9")
C_MUTED = hexc("#7A9484")
C_ERR = hexc("#FF6B6B")
C_WARN = hexc("#E8BE68")
C_USER_BG = hexc("#0F4026")
C_USER_BORDER = hexc("#1C6B40")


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


def measure_text(text: str, font_size, bold: bool = False) -> tuple:
    """Ukuran alami teks (tanpa pembungkusan)."""

    core = CoreLabel(text=text, font_size=font_size, bold=bold)
    core.refresh()

    return core.texture.size if core.texture else (0, 0)


def stop_animations(widget):
    """Hentikan semua timer animasi di dalam widget yang akan dibuang."""

    for child in widget.walk(restrict=True):
        stop = getattr(child, "stop", None)

        if callable(stop) and child is not widget:
            stop()


# ==========================================
# WIDGET DASAR
# ==========================================

class Panel(BoxLayout):
    """BoxLayout dengan latar membulat + garis tepi (bisa dianimasikan)."""

    bg = ListProperty([0, 0, 0, 0])
    border = ListProperty([0, 0, 0, 0])
    radius = NumericProperty(dp(14))
    border_w = NumericProperty(dp(1))

    def __init__(self, **kwargs):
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
        self._bg_rect.radius = [self.radius]

        self._bd_color.rgba = self.border
        self._bd_line.rounded_rectangle = (
            self.x, self.y, self.width, self.height, self.radius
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

    # ----- siklus animasi -----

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
        # hentikan timer saat widget dilepas agar tidak bocor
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

        # glow (tekstur gradien radial)
        r = (self.logo_size * 0.5 + self.pad * 0.95) * 1.25

        a = (0.30 + 0.30 * pulse) * self.glow * self.alpha
        a *= 1.6 if self.active else 1.0

        self._glow_c.a = min(max(a, 0.0), 0.95)
        self._glow.pos = (cx - r, cy - r)
        self._glow.size = (2 * r, 2 * r)

        # cincin orbit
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

        # logo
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
                    (0.85, 0.88, dp(260), 0.030, 0.0),
                    (0.10, 0.10, dp(240), 0.024, 2.1),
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
            d["c"].a = d["a"] * 0.8 * self.alpha
            d["e"].pos = (d["x"] - d["r"], d["y"] - d["r"])
            d["e"].size = (2 * d["r"], 2 * d["r"])


class IconButton(ButtonBehavior, Widget):
    """Tombol ikon yang digambar sendiri (tanpa glyph font)."""

    def __init__(self, kind="dots", **kwargs):
        super().__init__(
            size_hint=(None, None), size=(dp(44), dp(44)), **kwargs
        )

        self.kind = kind
        self._shade = 0.0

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


class SendButton(ButtonBehavior, Widget):
    """Tombol kirim bulat dengan panah; menyala hijau saat ada teks."""

    ready = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(
            size_hint=(None, None), size=(dp(42), dp(42)), **kwargs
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
            self._glow_c.a = 0.55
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
    """Saran cepat di tampilan awal."""

    def __init__(self, text, callback, **kwargs):
        super().__init__(
            size_hint_y=None, height=dp(46), radius=dp(16),
            bg=hexc("#22E27A", 0.07), border=C_BORDER,
            padding=[dp(14), 0], **kwargs
        )

        self.text = text
        self.callback = callback

        self.add_widget(Label(
            text=text, color=hexc("#BFE8CD"), font_size=sp(13.5),
            halign="left", valign="middle"
        ))
        self.children[0].bind(
            size=lambda w, s: setattr(w, "text_size", (s[0], s[1]))
        )

        self.bind(state=self._state)
        self.bind(on_release=lambda *_: self.callback(self.text))

    def _state(self, *_):
        if self.state == "down":
            self.bg = hexc("#22E27A", 0.2)
            self.border = C_GREEN
        else:
            self.bg = hexc("#22E27A", 0.07)
            self.border = C_BORDER


class TextButton(ButtonBehavior, Panel):
    """Tombol teks kecil (Salin / Ulang / Simpan / Batal)."""

    def __init__(self, text, primary=False, **kwargs):
        self.primary = primary

        super().__init__(
            size_hint=kwargs.pop("size_hint", (None, None)),
            size=kwargs.pop("size", (dp(64), dp(32))),
            radius=kwargs.pop("radius", dp(10)),
            bg=C_GREEN if primary else hexc("#12241A"),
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
            self.bg = hexc("#1F3B2B") if self.state == "down" else hexc("#12241A")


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
            count=30, alpha=1.0, blobs=True, pos_hint={"x": 0, "y": 0}
        ))

        self.logo = AnimatedLogo(
            logo_size=dp(150), pad=dp(52), orbit=True, glow=1.2,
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
            font_size=sp(10.5), color=hexc("#7DFFB0", 0.8),
            halign="center", size_hint=(1, None), height=dp(36),
            pos_hint={"center_x": 0.5, "center_y": 0.345}, opacity=0
        )
        self.add_widget(self.subtitle)

        self.bar = GlowBar(
            size_hint=(None, None), size=(dp(240), dp(4)),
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

        # urutan animasi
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


class UserBubble(BoxLayout):
    """Gelembung pesan pengguna, rata kanan."""

    FONT = sp(15)

    def __init__(self, text, **kwargs):
        super().__init__(size_hint_y=None, **kwargs)

        self.text = text

        self.label = Label(
            text=text, size_hint=(None, None), color=hexc("#EAFBF0"),
            font_size=self.FONT, halign="left", valign="top"
        )

        self.bubble = Panel(
            size_hint=(None, None), radius=dp(18),
            bg=C_USER_BG, border=C_USER_BORDER
        )
        self.bubble.add_widget(self.label)

        self.add_widget(Widget())
        self.add_widget(self.bubble)

        self.bind(width=self._layout)
        self._layout()

    def _layout(self, *_):
        max_w = max(dp(80), self.width * 0.8 - dp(30))
        natural_w, _ = measure_text(self.text, self.FONT)
        wrap_w = min(max_w, max(natural_w + dp(3), dp(20)))

        self.label.text_size = (wrap_w, None)
        self.label.texture_update()

        tw, th = self.label.texture_size
        self.label.size = (max(tw, 1), max(th, 1))

        self.bubble.size = (self.label.width + dp(30), self.label.height + dp(22))
        self.bubble.padding = [dp(15), dp(11)]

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
            logo_size=dp(30), pad=dp(8), glow=0.9, always=False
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
            color=hexc("#5FCB8F"), font_size=sp(12.5)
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
            color=hexc("#DDEFE2"), font_size=sp(15), markup=False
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

    # ----- tata letak dinamis -----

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

        self.body.color = hexc("#FF8A8A") if error else hexc("#DDEFE2")

        if animate and text:
            self.status.text = "Terjadi kesalahan" if error else "Menulis jawaban..."
            self._show(self.status, self.body)

            self._shown = 0
            self._step = max(2, math.ceil(len(text) / 110))
            self.body.text = "|"

            self._type_event = Clock.schedule_interval(self._type_tick, 0.018)
        else:
            self._finish_typing(fade=False)

    def _type_tick(self, _dt):
        self._shown += self._step

        if self._shown >= len(self._full):
            self._stop_typing()
            self._finish_typing(fade=True)
        else:
            self.body.text = self._full[:self._shown] + "|"

        self.on_grow()

    def _stop_typing(self):
        if self._type_event is not None:
            self._type_event.cancel()
            self._type_event = None

    def _finish_typing(self, fade):
        self.status.text = (
            "Terjadi kesalahan" if self._error else "Selesai berpikir"
        )
        self.body.text = self._full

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

    # ----- aksi -----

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
            logo_size=dp(84), pad=dp(32), orbit=True, bob=True, glow=1.1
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
# APLIKASI
# ==========================================

class CargoMobile(App):
    server_url = StringProperty(DEFAULT_SERVER_URL)
    api_token = StringProperty(DEFAULT_API_TOKEN)
    user_name = StringProperty("")
    user_id = StringProperty(DEFAULT_USER_ID)
    busy = BooleanProperty(False)

    # ======================================
    # BUILD
    # ======================================

    def build(self):
        self.title = "C.A.R.G.O Mobile"

        if LOGO_FILE.exists():
            self.icon = str(LOGO_FILE)

        Window.clearcolor = C_BG
        Window.softinput_mode = "resize"

        self._load_settings()

        self.session_id = uuid.uuid4().hex
        self.messages = []        # {"role","text","error"}
        self.rows = []
        self.pending = None
        self.empty = None
        self.splash_active = True
        self._modal = None
        self._toast = None

        self.root_fl = FloatLayout()

        main = BoxLayout(
            orientation="vertical", pos_hint={"x": 0, "y": 0}
        )
        main.add_widget(self._build_header())

        self.chat_area = FloatLayout()
        self.chat_area.add_widget(
            ParticleLayer(
                count=18, alpha=0.55, blobs=True,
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
            spacing=dp(16), padding=[dp(14), dp(12), dp(14), dp(14)]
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

        Clock.schedule_once(lambda *_: self.check_server(), 0.4)

        return self.root_fl

    def on_pause(self):
        return True

    # ----- header -----

    def _build_header(self):
        header = BoxLayout(
            size_hint_y=None, height=dp(58), spacing=dp(6),
            padding=[dp(10), dp(4), dp(6), dp(4)]
        )

        with header.canvas.before:
            Color(*hexc("#050A07"))
            bg = Rectangle(pos=header.pos, size=header.size)
            Color(*hexc("#0F2216"))
            line = Line(points=[0, 0, 0, 0], width=dp(1))

        def sync(*_):
            bg.pos = header.pos
            bg.size = header.size
            line.points = [
                header.x, header.y, header.right, header.y
            ]

        header.bind(pos=sync, size=sync)

        logo = AnimatedLogo(logo_size=dp(30), pad=dp(8), glow=0.9, fps=20)
        brand = Label(
            text="C.A.R.G.O", bold=True, font_size=sp(17),
            color=C_TEXT, halign="left", valign="middle",
            size_hint_x=None, width=dp(104)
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

        menu = IconButton("dots")
        menu.bind(on_release=lambda *_: self.open_menu())

        header.add_widget(logo)
        header.add_widget(brand)
        header.add_widget(pill_wrap)
        header.add_widget(menu)

        return header

    def _fit_pill(self):
        self.status_pill.width = (
            self.status_dot.width + self.status_label.texture_size[0] + dp(22)
        )

    # ----- composer -----

    def _build_composer(self):
        outer = BoxLayout(
            size_hint_y=None, height=dp(78),
            padding=[dp(12), dp(8), dp(12), dp(12)]
        )

        self.composer = Panel(
            radius=dp(26), bg=hexc("#0B160F"), border=hexc("#22E27A", 0.18),
            border_w=dp(1.2)
        )

        self.input = TextInput(
            hint_text="Tanyakan apa saja kepada CARGO...",
            multiline=True, background_normal="", background_active="",
            background_color=[0, 0, 0, 0], foreground_color=C_TEXT,
            hint_text_color=hexc("#5E7C6B"), cursor_color=C_GREEN,
            selection_color=hexc("#22E27A", 0.35),
            padding=[dp(18), dp(14), dp(8), dp(12)], font_size=sp(15)
        )
        self.input.bind(
            text=self._on_input_changed,
            focus=self._on_input_focus,
            minimum_height=self._fit_composer
        )

        send_wrap = AnchorLayout(
            anchor_y="bottom", size_hint_x=None, width=dp(54),
            padding=[0, 0, dp(6), dp(6)]
        )
        self.send_btn = SendButton()
        self.send_btn.bind(on_release=lambda *_: self.send_message())
        send_wrap.add_widget(self.send_btn)

        self.composer.add_widget(self.input)
        self.composer.add_widget(send_wrap)
        outer.add_widget(self.composer)

        self._composer_outer = outer
        return outer

    def _fit_composer(self, *_):
        inner = max(dp(54), min(self.input.minimum_height + dp(4), dp(150)))
        self._composer_outer.height = inner + dp(20)

    def _on_input_changed(self, *_):
        self.send_btn.ready = bool(self.input.text.strip()) and not self.busy

    def _on_input_focus(self, _widget, focused):
        Animation(
            border=hexc("#22E27A", 0.75 if focused else 0.18),
            d=0.3, t="out_cubic"
        ).start(self.composer)

    # ======================================
    # SPLASH & TAMPILAN AWAL
    # ======================================

    def _on_splash_reveal(self):
        self.splash_active = False

        if self.empty is not None:
            self.empty.play(0.15)

    def _on_splash_done(self):
        pass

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
        # saat keyboard muncul area chat menyempit; sembunyikan sapaan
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
            bg=hexc("#0A120D"), border=C_BORDER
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
            "API token", self.api_token, "Masukkan API token", password=True,readonly=True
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
            size_hint=(0.92, None), height=dp(430),
            background="", background_color=[0, 0, 0, 0],
            overlay_color=[0, 0, 0, 0.62]
        )
        panel.pos_hint = {"x": 0, "y": 0}
        modal.add_widget(panel)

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
            radius=dp(16), bg=hexc("#0A120D"), border=C_BORDER
        )

        modal = ModalView(
            size_hint=(None, None), size=(dp(220), dp(8 * 2 + 3 * 48 + 4)),
            pos_hint={"right": 0.97, "top": 0.93},
            background="", background_color=[0, 0, 0, 0],
            overlay_color=[0, 0, 0, 0.35]
        )

        for label, action in (
            ("Obrolan baru", self.new_chat),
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
            radius=dp(20), bg=hexc("#0C1710"),
            border=hexc("#FF6B6B", 0.6) if error else C_BORDER,
            pos_hint={"center_x": 0.5, "y": 0.15}, opacity=0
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
        # tombol kembali Android
        if key == 27:
            if self.splash_active:
                self.splash.finish()
                return True

            if self._modal is not None:
                self._modal.dismiss()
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
        # ikuti teks yang diketik, kecuali pengguna menggulir ke atas
        if self.chat_scroll.scroll_y < 0.12:
            self._scroll_bottom()

    def send_message(self):
        message = self.input.text.strip()

        if not message or self.busy:
            return

        if not self.server_url or not self.api_token:
            self.toast("Atur alamat server terlebih dahulu.", error=True)
            self.open_settings()
            return

        self.input.text = ""
        self._dispatch(message, add_user=True)

    def _dispatch(self, message, add_user):
        if add_user:
            if not self.messages:
                self._hide_empty()

            self.messages.append(
                {"role": "user", "text": message, "error": False}
            )
            self._add_row(UserBubble(message))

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
            "user_name": self.user_name or "Pengguna",
            "session_id": self.session_id
        }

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

        self.set_status("offline" if error and "terhubung" in answer else "online")
        self._on_input_changed()

        if bubble is not None:
            bubble.set_answer(answer, error, animate=True)
            self._scroll_bottom()

    def regenerate(self):
        if self.busy or not self.messages:
            return

        # buang jawaban terakhir (data + tampilan)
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

        self._dispatch(last_user["text"], add_user=False)

    def new_chat(self):
        if self.busy:
            self.toast("Tunggu CARGO selesai menjawab.")
            return

        self.messages.clear()
        self.session_id = uuid.uuid4().hex
        self.rows.clear()
        self.messages_box.clear_widgets()
        self.pending = None

        self._show_empty()


if __name__ == "__main__":
    CargoMobile().run()