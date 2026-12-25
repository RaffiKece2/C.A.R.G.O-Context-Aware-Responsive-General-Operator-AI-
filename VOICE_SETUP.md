# C.A.R.G.O Voice — Windows + Android

Voice Mode uses a client/server design:
- The **laptop/server** runs FastAPI, faster-whisper, Piper, and stores the ONNX model.
- The **Windows client** records with `sounddevice` and plays WAV through Kivy.
- The **Android APK** records AAC/M4A with Android `MediaRecorder` and plays the WAV returned by the server.
- The APK does not bundle or run the 63 MB Piper ONNX model.

## 1. Windows server setup

Run these commands from the project root (`cargo_mobile`) in the same Python environment used for the server:

```powershell
py -m pip install --upgrade pip
py -m pip install fastapi uvicorn requests python-multipart faster-whisper piper-tts
```

The server automatically looks for this model:

```text
core/voice/models/piper/id_ID-news_tts-medium.onnx
core/voice/models/piper/id_ID-news_tts-medium.onnx.json
```

If the `piper` executable is not on PATH, set its full path. Optional configuration:

```powershell
$env:CARGO_HOST = "0.0.0.0"
$env:CARGO_PORT = "8001"
$env:CARGO_API_TOKEN = "C.A.R.G.Obyraffi"
$env:CARGO_WHISPER_MODEL = "base"
$env:CARGO_WHISPER_DEVICE = "cpu"
$env:CARGO_WHISPER_COMPUTE = "int8"
# Only set these if automatic detection does not work:
# $env:CARGO_PIPER_BIN = "C:\path\to\piper.exe"
# $env:CARGO_PIPER_MODEL = "C:\path\to\id_ID-news_tts-medium.onnx"

py mobile/server.py
```

Check the server from another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health -Headers @{"X-API-Key"="C.A.R.G.Obyraffi"}
```

`piper_available` should be `True` before testing speech synthesis. The first faster-whisper request may take longer because its model is loaded lazily.

## 2. Windows desktop/client setup

In a separate terminal:

```powershell
py -m pip install kivy==2.3.1 requests sounddevice numpy
py main.py
```

Set the server URL in CARGO settings to `http://127.0.0.1:8001` when the server and client run on the same laptop.

## 3. Android APK

The APK connects to the laptop server over the same Wi-Fi network. Find the laptop's LAN IPv4 address with `ipconfig`, then set CARGO's server URL to:

```text
http://IP-LAPTOP:8001
```

For example, replace `IP-LAPTOP` with the laptop's actual IPv4 address. Allow Python through Windows Firewall for private networks and make sure both devices use the same network.

Build from WSL/Linux:

```bash
cd mobile
buildozer android clean
buildozer -v android debug
```

The Buildozer requirements include Kivy, Requests, Plyer, and Pyjnius. The APK requests `RECORD_AUDIO` at runtime. If Android displays the permission prompt, allow it and tap **MULAI MEREKAM** again.

## 4. Voice test order

1. Start the laptop server.
2. Open `/health` with the API key and check `piper_available`.
3. Start the Windows client and test Voice Mode.
4. Install the APK, configure the laptop LAN URL, and test Android microphone permission.
5. Speak for at least 1–2 seconds before pressing stop.

## Troubleshooting

- `piper_available: false`: install `piper-tts`, check that `piper` is on PATH, and verify both ONNX and JSON files exist.
- `faster-whisper belum terpasang`: install `faster-whisper` in the server's Python environment.
- `/speech/transcribe` returns 500 for M4A: install FFmpeg and ensure it is available to CTranslate2/faster-whisper.
- Android cannot connect: use the laptop LAN IP, not `127.0.0.1`; check Windows Firewall and Wi-Fi isolation.
- No microphone on Windows: check Windows microphone privacy permissions and the default input device.
- Android recording fails: grant microphone permission and retry; record at least 1–2 seconds.

Voice Mode is push-to-talk. It is not an always-listening background service.
