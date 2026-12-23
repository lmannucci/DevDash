import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import devdash as app


class Tests(unittest.TestCase):
    def test_tasks(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"tasks"
            p.write_text("- [x] Test\n\nShip")
            self.assertEqual(app.tasks(p), ["[x] Test", "Ship"])

    @patch("devdash.subprocess.run")
    def test_github(self, run):
        run.return_value.stdout = b'[{"repository":{"full_name":"org/app"},"subject":{"title":"Release"}}]'
        self.assertEqual(app.inbox(), ["org/app  /  Release"])

    @patch("devdash.urllib.request.urlopen")
    def test_weather(self, get):
        get.return_value = io.BytesIO(b'{"current":{"temperature_2m":17,"wind_speed_10m":7,"precipitation":0}}')
        self.assertIn("17 °C", app.weather((1, 2)))

    def test_cache(self):
        with patch("devdash.inbox", side_effect=TimeoutError) as fetch:
            for _ in range(2):
                self.assertEqual(app.cached("test", 10, fetch, "offline"), "offline")
            fetch.assert_called_once()
