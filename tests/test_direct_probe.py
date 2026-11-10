import importlib.util
from pathlib import Path
import unittest


SPEC = importlib.util.spec_from_file_location(
    "probe_direct", Path(__file__).resolve().parents[1] / "tools/probe_direct.py"
)
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


class DirectProbeTests(unittest.TestCase):
    def test_unusable_formats_do_not_hide_usable_audio(self):
        response = {"streamingData": {"adaptiveFormats": [
            {"itag": 1, "mimeType": "audio/mp4", "signatureCipher": "encrypted"},
            {"itag": 2, "mimeType": "audio/mp4", "url": "https://x.googlevideo.com/a?n=challenge"},
            {"itag": 3, "mimeType": "audio/mp4", "url": "https://x.googlevideo.com/a", "drmFamilies": ["WIDEVINE"]},
            {"itag": 140, "mimeType": "audio/mp4", "url": "https://x.googlevideo.com/a"},
        ]}}
        self.assertEqual([item["itag"] for item in PROBE.audio_formats(response)], [140])

    def test_transport_rejects_unexpected_target_before_connecting(self):
        transport = PROBE.Transport()
        for url in ("http://www.youtube.com/a", "https://example.com/a", "https://www.youtube.com:8080/a"):
            with self.assertRaises(ValueError):
                transport.request("GET", url, {})
        self.assertEqual(transport.connections, {})


if __name__ == "__main__":
    unittest.main()
