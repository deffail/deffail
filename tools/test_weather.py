"""Offline checks with an isolated repository and a local bare remote."""

import tempfile
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch
import weather
from datetime import datetime, timedelta, timezone


class Tests(TestCase):
    def test_drizzle(self):
        rows = [
            dict(icaoId=id, obsTime=5000, cover="OVC", rawOb="OVC TEMPO -FZDZ")
            for id in ("UUEE", "UUDD")
        ]
        self.assertEqual(weather.corroborate(rows, 5200), "clouds")
        self.assertEqual(weather.corroborate(rows, 9000), "drizzle")
        self.assertEqual(weather.corroborate(rows[:1], 5200), "drizzle")
        rows[1]["wxString"] = "-FZDZ"
        self.assertEqual(weather.corroborate(rows, 5200), "drizzle")

    def test_select(self):
        for code, name in [
            (0, "clear"),
            (3, "clouds"),
            (45, "fog"),
            (53, "drizzle"),
            (63, "rain"),
            (75, "snow"),
            (99, "storm"),
        ]:
            self.assertEqual(
                weather.select(dict(time=900, weather_code=code), 1000), name
            )
        for code in (None, True, 100, "53"):
            with self.assertRaises(ValueError):
                weather.scene(code)
        for t in (0, 16000, None):
            with self.assertRaises(ValueError):
                weather.select(dict(time=t, weather_code=0), 10000)

    def test_sky(self):
        for month in (6, 12):
            midnight = datetime(2026, month, 21, tzinfo=weather.MSK)
            rise, setting = weather.sun_times(midnight)
            print(rise, setting)
            self.assertLess(rise.hour, 10)
            self.assertGreater(setting.hour, 14)
            for instant, expected in [
                (midnight, "night"),
                (rise - timedelta(minutes=46), "night"),
                (rise, "dawn"),
                (rise + timedelta(minutes=90), "day"),
                (setting, "evening"),
                (setting + timedelta(minutes=45), "night"),
            ]:
                self.assertEqual(
                    weather.sky(instant.astimezone(timezone.utc))[0], expected
                )
                self.assertEqual(
                    weather.sky(instant), weather.sky(instant.astimezone(timezone.utc))
                )

    def test_publication(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            weather, "ROOT", Path(tmp)
        ):
            git = weather.git
            git("init", "--quiet", "-b", "main")
            git("init", "--quiet", "--bare", "remote.git")
            git("remote", "add", "origin", str(Path(tmp) / "remote.git"))
            assets = Path(tmp) / "assets"
            assets.mkdir()
            for name in weather.SCENES:
                (assets / f"{name}.gif").write_bytes(
                    (
                        Path(__file__).resolve().parents[1] / "assets" / f"{name}.gif"
                    ).read_bytes()
                )
            git("add", "assets")
            git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                "commit",
                "-qm",
                "Initial scenes",
            )
            original = git("rev-parse", "main")

            def head():
                return git("ls-remote", "--heads", "origin", weather.BRANCH).split()[0]

            previous = None
            for name in [
                "rain",
                "rain",
                "storm",
                "snow",
                "fog",
                "clear",
                "clouds",
                "rain",
            ]:
                weather.publish(name, "day", assets / f"{name}.gif")
                sha = head()
                self.assertEqual(
                    git("rev-parse", sha + ":city.gif"),
                    git("rev-parse", f"main:assets/{name}.gif"),
                )
                self.assertEqual(git("ls-tree", "--name-only", sha), "city.gif")
                if previous:
                    self.assertEqual(sha == previous[0], name == previous[1])
                previous = sha, name
            self.assertEqual(original, git("rev-parse", "main"))
            self.assertEqual(git("ls-remote", "--heads", "origin", "main"), "")


if __name__ == "__main__":
    main()
