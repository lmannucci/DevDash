#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import sys
import time
import unicodedata

import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

import psutil


def show(rows, watch):
    width, height = shutil.get_terminal_size((90, 24))
    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ and os.getenv("TERM") != "dumb"
    if watch:
        print("\033[H\033[2J", end="")
        if len(rows) >= height:
            rows = rows[:max(0, height-2)] + [(215, "More below • enlarge window or run without --watch")]
    lines = []
    for shade, text in rows:
        space = width-1 if sys.stdout.isatty() else 10000
        line = ""
        for c in text:
            c = c if c.isprintable() else " "
            space -= 2 if unicodedata.east_asian_width(c) in "WF" else 1
            if space < 0:
                break
            line += c
        lines.append(f"\033[38;5;{shade}m{line}\033[0m" if color else line)
    print("\n".join(lines), flush=True)


def main():
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--watch", action="store_true", help="refresh until Ctrl+C")
    mode.add_argument("--json", action="store_true", help="export one snapshot")
    parser.add_argument("--demo", action="store_true", help="use fictional data")
    options(parser)
    args = parser.parse_args()
    if args.watch and (not sys.stdout.isatty() or os.getenv("TERM") == "dumb"):
        parser.error("--watch needs an interactive terminal")
    try:
        if args.watch:
            print("\033[?1049h\033[?25l", end="", flush=True)
        step = 0
        while True:
            data = collect(args, step)
            if args.json:
                print(json.dumps(data, indent=2))
                return
            show(render(data, time.strftime("%H:%M:%S")), args.watch)
            if not args.watch:
                return
            step += 1
            time.sleep(2)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    except (OSError, psutil.Error) as exc:
        raise SystemExit(f"Cannot read system data: {exc}") from None
    finally:
        if args.watch:
            print("\033[?25h\033[?1049l", end="", flush=True)


DESCRIPTION = "System vitals, tasks, GitHub inbox and weather."
CACHE = {}


def coordinates(value):
    try:
        lat, lon = map(float, value.split(","))
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("expected latitude,longitude")


def options(parser):
    parser.add_argument("--tasks", type=Path, default=Path.home()/".devdash.txt",
                        help="UTF-8 checklist file")
    parser.add_argument("--github", action="store_true", help="use authenticated GitHub CLI")
    parser.add_argument("--weather", type=coordinates, metavar="LAT,LON",
                        help="get current conditions from Open-Meteo")


def inbox():
    result = subprocess.run(["gh", "api", "--hostname", "github.com", "notifications?per_page=5"],
                            capture_output=True, timeout=6, check=True,
                            env=dict(os.environ, GH_PROMPT_DISABLED="1"))
    return [item["repository"]["full_name"] + "  /  " + item["subject"]["title"]
            for item in json.loads(result.stdout)] or ["No unread notifications"]


def weather(coords):
    query = urllib.parse.urlencode(dict(latitude=coords[0], longitude=coords[1],
                                        current="temperature_2m,wind_speed_10m,precipitation"))
    with urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?" + query, timeout=5) as response:
        now = json.load(response)["current"]
    return (f"{now['temperature_2m']} °C   •   Wind {now['wind_speed_10m']} km/h"
            f"   •   Precipitation {now['precipitation']} mm")


def cached(key, ttl, fetch, fallback):
    if key not in CACHE or time.monotonic() >= CACHE[key][0]:
        try:
            value = fetch()
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
            value = fallback
        CACHE[key] = time.monotonic()+ttl, value
    return CACHE[key][1]


def tasks(path):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return [f"Create {path} with one task per line"]
    except (OSError, UnicodeError):
        return ["Cannot read checklist"]
    return [s.strip().removeprefix("- ") for s in lines if s.strip()]


def collect(args, step):
    if args.demo:
        return dict(cpu=[27, 54, 42, 18][step % 4], memory=48+step%4, disk=63,
                    tasks=["[x] Review API changes", "[ ] Publish terminal preview", "[ ] Update docs"],
                    github=["nova/editor  /  #42 Improve search", "nova/cli  /  Release v1.4"],
                    weather="19 °C   •   Wind 12 km/h   •   Precipitation 0 mm")
    return dict(cpu=psutil.cpu_percent(.15), memory=psutil.virtual_memory().percent,
                disk=psutil.disk_usage("/").percent, tasks=tasks(args.tasks),
                github=cached("gh", 120, inbox, ["Unavailable • check gh auth status and permissions"])
                if args.github else ["Enable with --github"],
                weather=cached(args.weather, 900, lambda: weather(args.weather), "Weather unavailable")
                if args.weather else "Enable with --weather LAT,LON")


def render(data, clock):
    rows = [(213, f" ◆ DEVDASH       /   WORKSPACE                      {clock}"),
            (60, " ─" + "─"*62)]
    for label, key, shade in [("CPU", "cpu", 87), ("RAM", "memory", 141), ("ROOT", "disk", 215)]:
        n = round(data[key]*.28)
        rows.append((shade, f"   {label:<8}" + "━"*n + "·"*(28-n) + f"   {data[key]:5.1f}%"))
    for title, entries in [("CHECKLIST", data["tasks"] or ["No tasks"]),
                           ("GITHUB", data["github"]), ("WEATHER", [data["weather"]])]:
        rows.append((213, " ── " + title + " " + "─"*(59-len(title))))
        rows.extend((253, "   " + entry) for entry in entries)
    return rows


if __name__ == "__main__":
    main()
