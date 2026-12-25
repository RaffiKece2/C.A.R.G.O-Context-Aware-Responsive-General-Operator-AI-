"""Regression test: voice modules must be importable as a core package."""
import unittest


class VoiceImportTests(unittest.TestCase):
    def test_voice_modules_import(self):
        from core.voice.audio_manager import AudioManager
        from core.voice.speech_to_text import transcribe
        from core.voice.text_to_speech import synthesize

        self.assertTrue(callable(AudioManager))
        self.assertTrue(callable(transcribe))
        self.assertTrue(callable(synthesize))


if __name__ == "__main__":
    unittest.main()
