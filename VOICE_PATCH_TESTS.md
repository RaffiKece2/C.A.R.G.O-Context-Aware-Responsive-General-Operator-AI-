# CARGO Voice Patch — Validation Report

## Applied changes
- `core/voice/audio_manager.py`: safer platform detection, microphone permission retry on Android, unique temporary recordings, recorder cleanup, and clearer Windows/Android errors.
- `core/voice/speech_to_text.py`: validates audio input and returns readable network/API errors.
- `core/voice/text_to_speech.py`: validates response WAV data and reports readable API/network errors.
- `mobile/server.py`: automatically resolves the bundled Piper ONNX + JSON config, checks the Piper executable, validates uploads/text, cleans temporary files, and exposes Piper status through `/health`.
- `main.py`: prevents duplicate recording actions, runs network work off the Kivy UI thread, cleans temporary audio, and safely stops active recording/playback when leaving Voice Mode.
- `mobile/buildozer.spec`: keeps native Android requirements lean; Piper and faster-whisper remain on the laptop server.
- `VOICE_SETUP.md` and `requirements-server.txt`: updated setup and test instructions.
- `tests/test_voice_server.py`: API smoke tests.

## Checks performed in this environment
- Python syntax compilation: all 18 Python files passed.
- FastAPI smoke tests: 5/5 passed.
- Confirmed the default ONNX model and its JSON config are found.
- Confirmed API-key enforcement and Piper error handling.
- Confirmed the synthesize endpoint returns a valid WAV response when the Piper process is simulated.

## Not hardware-tested here
This environment does not have Kivy, Piper, faster-whisper, Windows microphone hardware, Android SDK/Buildozer, or a physical Android device. Therefore a real microphone/playback test and APK build cannot honestly be marked as passed. Follow `VOICE_SETUP.md` to perform those final device checks.
