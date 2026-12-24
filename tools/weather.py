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
URL = "https://api.open-meteo.com/v1/forecast?latitude=55.75&longitude=37.62&current=weather_code&timeformat=unixtime"
BRANCH = "refs/heads/profile-weather"
SCENES = {
    "clear": {0, 1},
    "clouds": {2, 3},
    "fog": {45, 48},
    "rain": {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82},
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
    """Reuse an existing GIF blob. Never write to the checked-out branch."""
    if name not in SCENES:
        raise ValueError(name)
    blob = git("rev-parse", "--verify", f"HEAD:assets/{name}.gif")
    tree = git("mktree", "-z", stdin=f"100644 blob {blob}\tcity.gif\0")
    parent = []
    if git("ls-remote", "--heads", "origin", BRANCH):
        git("fetch", "--no-tags", "--depth=1", "origin", BRANCH)
        old = git("rev-parse", "FETCH_HEAD")
        if git("ls-tree", "--name-only", old) != "city.gif":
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
