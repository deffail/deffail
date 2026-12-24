"""Select the Moscow scene. Read-only unless --publish is explicitly passed."""

import argparse
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
URL = "https://api.open-meteo.com/v1/forecast?latitude=55.75&longitude=37.62&current=weather_code,precipitation&timeformat=unixtime"
BRANCH = "refs/heads/profile-weather"
SCENES = {
    "clear": {0, 1},
    "clouds": {2, 3},
    "fog": {45, 48},
    "drizzle": {51, 53, 55, 56, 57, 61, 66, 80},
    "rain": {63, 65, 67, 81, 82},
    "snow": {71, 73, 75, 77, 85, 86},
    "storm": {95, 96, 99},
}


def scene(code):
    if type(code) is int:
        for name, codes in SCENES.items():
            if code in codes:
                return name
    raise ValueError(f"Unknown WMO code: {code!r}")


def select(current, now):
    stamp = current["time"]
    if type(stamp) is not int or not -300 <= now - stamp <= 3600:
        raise ValueError("Weather timestamp is outside the freshness window")
    return scene(current["weather_code"])


METAR_URL = "https://aviationweather.gov/api/data/metar?ids=UUEE,UUDD,UUWW&format=json"


def corroborate(reports, now):
    # Only current weather counts, never TEMPO or other forecast groups.
    recent = {}
    for row in reports:
        if not isinstance(row, dict):
            continue
        station = row.get("icaoId")
        stamp = row.get("obsTime")
        if (
            station not in ("UUEE", "UUDD", "UUWW")
            or type(stamp) != int
            or not -300 <= now - stamp <= 2700
        ):
            continue
        if not row.get("rawOb") or not row.get("cover"):
            continue
        if station not in recent or stamp > recent[station][0]:
            recent[station] = (stamp, str(row.get("wxString") or ""))
    print("Recent observations:", recent)
    if len(recent) < 2:
        return "drizzle"
    if any(
        code in wx
        for _, wx in recent.values()
        for code in ("RA", "DZ", "SN", "PL", "SG", "GR", "GS")
    ):
        return "drizzle"
    return "clouds"


def fetch():
    request = Request(
        URL, headers={"User-Agent": "deffail-profile/1.0", "Cache-Control": "no-cache"}
    )
    with urlopen(request, timeout=15) as response:
        current = json.load(response)["current"]
        # The scheduled job always uses its own clock. Local previews can run
        # on machines with skewed clocks. Prefer the API date there.
        now = time.time()
        if os.getenv("GITHUB_ACTIONS") != "true" and response.headers.get("Date"):
            now = parsedate_to_datetime(response.headers["Date"]).timestamp()
    name = select(current, now)
    if name == "drizzle":
        mm = current.get("precipitation")
        if mm == 0:
            name = "clouds"
        elif mm is None or mm <= 0.1:
            try:
                req = Request(
                    METAR_URL,
                    headers={
                        "User-Agent": "deffail-profile/1.0 (github.com/deffail/deffail)"
                    },
                )
                with urlopen(req, timeout=10) as response:
                    name = corroborate(json.load(response), now)
            except (OSError, ValueError, TypeError):
                print("No station data; using model drizzle")
    print("Precipitation (mm per interval):", current.get("precipitation"))
    print(
        datetime.fromtimestamp(current["time"], timezone.utc).isoformat(),
        "WMO",
        current["weather_code"],
        name,
    )
    return name


def git(*args, stdin=None):
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        input=stdin,
        check=True,
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE,
    ).stdout.strip()


def publish(name):
    """Publish both GIFs atomically. Never write to the checked-out branch."""
    if name not in SCENES:
        raise ValueError(name)
    blob = git("rev-parse", "--verify", f"HEAD:assets/{name}.gif")
    pet = git("rev-parse", "--verify", f"HEAD:assets/{name}-pet.gif")
    tree = git(
        "mktree",
        "-z",
        stdin=f"100644 blob {blob}\tcity.gif\0" + "100644 blob " + pet + "\tpet.gif\0",
    )
    parent = []
    if git("ls-remote", "--heads", "origin", BRANCH):
        git("fetch", "--no-tags", "--depth=1", "origin", BRANCH)
        old = git("rev-parse", "FETCH_HEAD")
        if git("ls-tree", "--name-only", old) not in ("city.gif", "city.gif\npet.gif"):
            raise RuntimeError(
                "Unexpected content on profile-weather. Refusing to modify it."
            )
        if git("rev-parse", old + "^{tree}") == tree:
            print("Same scene. No commit.")
            return
        parent = ["-p", old]
    commit = git(
        "-c",
        "user.name=github-actions[bot]",
        "-c",
        "user.email=41898282+github-actions[bot]@users.noreply.github.com",
        "commit-tree",
        tree,
        *parent,
        "-m",
        f"City weather: {name}",
    )
    git("push", "origin", f"{commit}:{BRANCH}")
    print("Published", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publish",
        action="store_true",
        help="Update the profile-weather branch on origin",
    )
    args = parser.parse_args()
    for attempt in range(3):
        try:
            chosen = fetch()
            break
        except (OSError, ValueError, TypeError, KeyError) as error:
            print(f"Weather unavailable ({attempt+1}/3): {error}")
            if attempt == 2:
                raise SystemExit("Previous image preserved.")
            time.sleep(2**attempt)
    if args.publish:
        publish(chosen)
