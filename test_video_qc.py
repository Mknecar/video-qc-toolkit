from pathlib import Path
import subprocess
import tempfile
import unittest

from video_qc import inspect


class SyntheticTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.clip = self.root / "synthetic clip.mp4"
        self.png = self.root / "frame.png"

    def generate(self, video, audio=False):
        args = ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", video]
        if audio:
            args += ["-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:a", "aac"]
        subprocess.run(args + ["-c:v", "mpeg4", str(self.clip)], check=True)

    def test_black_freeze_and_audio(self):
        self.generate("color=black:s=160x120:r=25:d=2", True)
        result = inspect(self.clip, 0.5, self.png)
        self.assertAlmostEqual(result["audio_minus_video_seconds"], -1, delta=0.06)
        self.assertEqual(result["freeze"], [{"start": 0.0, "end": None}])
        self.assertGreater(result["black"][0]["end"], 1.9)
        self.assertTrue(self.png.read_bytes().startswith(b"\x89PNG"))
        with self.assertRaises(FileExistsError):
            inspect(self.clip, 0, self.png)

    def test_moving_silent(self):
        self.generate("testsrc2=s=160x120:r=25:d=2")
        result = inspect(self.clip)
        self.assertFalse(result["has_audio"])
        self.assertIsNone(result["audio_minus_video_seconds"])
        self.assertEqual(result["black"] + result["freeze"], [])
        with self.assertRaises(ValueError):
            inspect(self.clip, 10, self.png)
        self.assertFalse(self.png.exists())

    def test_invalid(self):
        self.clip.write_bytes(b"invalid")
        with self.assertRaises(subprocess.CalledProcessError):
            inspect(self.clip)


if __name__ == "__main__":
    unittest.main()
