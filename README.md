# DevDash

Keep CPU, RAM, disk usage and your checklist in one terminal pane. Add unread GitHub notifications and local weather when you want them.

![DevDash showing sample data](preview.gif)

## Quick start

Use Linux, Python 3.10+ and a UTF-8 terminal. On Ubuntu or Debian, install the dependency with `sudo apt install python3-psutil`. Alternatively, run `python3 -m pip install -r requirements.txt` inside an active virtual environment.

From the project directory run

```bash
python3 devdash.py
python3 devdash.py --watch
python3 devdash.py --demo --watch
python3 devdash.py --json
```

Watch mode refreshes about every two seconds. Press Ctrl+C to exit. Use 80 or more columns for best results. Demo mode uses fictional data. JSON exports one snapshot. Set NO_COLOR=1 to disable colors.

To use the short command in the examples, define this Bash alias in the project directory. Keep your virtual environment active if using one.

```bash
alias devdash="python3 '$PWD/devdash.py'"
```

Run `python3 -m unittest -v` to test locally. GitHub Actions also runs the tests on pushes and pull requests.

## Personalize the dashboard

DevDash runs offline by default. Create `~/.devdash.txt` with one task per line, or use `--tasks PATH`. Edit the file in another pane to update watch mode. Plain text and Markdown checkboxes both work.

```text
- [x] Run the tests
- [ ] Review release notes
```

### GitHub

Install the GitHub CLI and sign in using `gh auth login`. Run `devdash --github --watch` to display up to five unread notifications from github.com. If access fails, check `gh auth status` and your notification permissions. Results refresh every two minutes. Private repository names and titles can appear on screen and in JSON.

### Weather

```bash
devdash --weather=51.50,-0.12 --watch
devdash --github --weather=-33.87,151.21 --tasks ./today.md
```

The weather option sends the specified latitude and longitude to [Open-Meteo](https://open-meteo.com/) for current conditions. Use approximate city coordinates. Weather data by Open-Meteo under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Watch mode caches readings for 15 minutes. The free endpoint is intended for non-commercial use.

CPU is sampled over 150 ms. ROOT reports usage of the filesystem mounted at /. In containers some metrics may reflect the host.
