"""Smoke tests for CARGO Voice API configuration and auth."""
import importlib.util
import unittest
import wave
from pathlib import Path
from unittest.mock import Mock, patch

PROJECT = Path(__file__).resolve().parents[1]
SERVER_PATH = PROJECT / "mobile" / "server.py"
spec = importlib.util.spec_from_file_location("cargo_voice_server_test", SERVER_PATH)
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class VoiceServerSmokeTests(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        self.client = TestClient(server.app)
        self.headers = {"X-API-Key": server.API_TOKEN}

    def test_default_piper_model_and_config_exist(self):
        model = server._resolve_piper_model_path()
        self.assertIsNotNone(model)
        self.assertTrue(model.is_file())
        self.assertTrue(Path(str(model) + ".json").is_file())

    def test_health_requires_api_key(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 401)

    def test_health_reports_voice_configuration(self):
        response = self.client.get("/health", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("piper_available", data)
        self.assertEqual(data["piper_model"], "indo_goreng.onnx")

    def test_synthesis_returns_clear_setup_error_without_piper_binary(self):
        with patch.object(server, "_resolve_piper_binary", return_value=None):
            response = self.client.post(
                "/speech/synthesize",
                json={"text": "Halo, saya CARGO."},
                headers=self.headers,
            )
        self.assertEqual(response.status_code, 503)
        self.assertIn("Executable Piper", response.json()["detail"])

    def test_synthesis_returns_wav_when_piper_process_succeeds(self):
        def fake_run(command, **kwargs):
            output_path = command[command.index("--output_file") + 1]
            with wave.open(output_path, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(22050)
                wav.writeframes(b"\\x00\\x00" * 2205)
            return Mock(returncode=0, stderr="", stdout="")

        with patch.object(server, "_resolve_piper_binary", return_value="piper"):
            with patch.object(server.subprocess, "run", side_effect=fake_run):
                response = self.client.post(
                    "/speech/synthesize",
                    json={"text": "Halo, saya CARGO."},
                    headers=self.headers,
                )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "audio/wav")
        self.assertTrue(response.content.startswith(b"RIFF"))


if __name__ == "__main__":
    unittest.main()
