from pathlib import Path
import os
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile


ARTIFACT = Path(__file__).resolve().parents[1] / "dist" / "haaska.zip"
with ZipFile(ARTIFACT) as archive:
    assert archive.testzip() is None
    assert "config.json" not in archive.namelist()
sys.path.insert(0, str(ARTIFACT))
import haaska


class PackageTests(unittest.TestCase):
    def test_discovery_forwarding(self):
        event = {"directive": {"header": {"namespace": "Alexa.Discovery", "name": "Discover"}}}
        response = {"event": {"payload": {"endpoints": []}}}
        with patch.dict(os.environ, {"HA_URL": "https://example.test/api/", "HA_TOKEN": "fixture"}):
            with patch.object(haaska.requests.Session, "post", autospec=True) as post:
                post.return_value.json.return_value = response
                self.assertEqual(haaska.event_handler(event, None), response)
                session, url = post.call_args.args
                self.assertEqual(url, "https://example.test/api/alexa/smart_home")
                self.assertEqual(session.headers["Authorization"], "Bearer fixture")
                self.assertTrue(session.verify)
                self.assertEqual(haaska.json.loads(post.call_args.kwargs["data"]), event)

    def test_legacy_config(self):
        config = haaska.Configuration(opts_dict={
            "ha_url": "https://example.api",
            "ssl_client": ["client.pem", "key.pem"],
        })
        self.assertEqual(config.url, "https://example.api")
        self.assertEqual(config.ssl_client, ("client.pem", "key.pem"))


if __name__ == "__main__":
    unittest.main()
