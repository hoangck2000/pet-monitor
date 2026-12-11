# Pet Monitor

[Tiếng Việt](README.md) · **English**

Pixel pets that roam your Windows desktop: cat, dog, rabbit, bird and hamster. Each species has its own
habits, lines and speech bubble style, and when several share the screen they play together.

![Pets roaming the desktop](designs/demo.gif)

![Speech bubbles per species](designs/bubbles.png)

## Features

- **5 species, up to 4 pets at once:** the cat climbs walls and pounces; the dog sniffs, digs and fetches;
  the rabbit hops and nibbles; the bird flies and perches on window edges; the hamster runs its wheel and
  stuffs its cheeks. Every pet has its own name, coat and babies.
- **Pets play together** once there are 2 or more (configurable): the dog chases the cat, the cat stalks the
  bird, they sniff hello, sing, nap side by side…
- **Play with them:** pet, feed, drag and throw, toys (yarn, ball, toy mouse), cursor chasing, typing along
  with you. Particle effects, soft drop shadows and speech bubbles with shadowed text.
- **Reminders:** break reminder (any number of minutes), low battery alert, timer.
- **Weather and seasons:** holiday hats, an umbrella when it rains (Open-Meteo, optional).
- **Claude Code link (optional):** the main pet reacts to what Claude is doing when used with the
  `pet-cat` mod.
- **Stays out of the way:** hides while a game, video or slideshow is full screen; opens at sign-in only if
  you say yes (asked once, on first launch).
- **Settings window** with instant apply; Vietnamese / English; up to 60 FPS; system tray icon.

![Settings window](designs/settings_en.png)

## Install

1. Download `PetMonitor-<version>-win64.zip` from [Releases](../../releases).
2. Unzip it and run `PetMonitor.exe`.
3. Right-click a pet or the tray icon → **Settings**.

Settings and pet state live in `%APPDATA%\PetMonitor`. If something goes wrong, the error log is
`%APPDATA%\PetMonitor\logs\pet-monitor.log` (or Settings → **Error log**); a feature that fails tells you
through the main pet and turns itself off while the rest keeps running.

## Run from source

Requires Windows and Python 3.12.

```powershell
python -m venv .venv
.venv\Scripts\pip install pillow pystray pyinstaller
.venv\Scripts\pythonw PetMonitor.pyw
```

Check the environment without opening any window:

```powershell
.venv\Scripts\python PetMonitor.pyw --check
```

Other switches: `--settings` opens the settings window of the running app, `--quit` closes it.

## Build

```powershell
.\build.ps1 -DryRun     # print the steps only
.\build.ps1             # build into dist\PetMonitor
.\build.ps1 -Install    # build, then install to %LOCALAPPDATA%\Programs\PetMonitor (old copy moved to a backup folder)
```

## Release a new version

1. Bump `APP_VERSION` in `pet_monitor/store.py`, e.g. `"1.1.0"`, and commit.
2. Tag and push: `git tag -a v1.1.0 -m "Pet Monitor 1.1.0"`, then `git push origin v1.1.0`.
3. GitHub Actions (`.github/workflows/release.yml`) builds `PetMonitor.exe` on Windows, checks that the tag
   matches `APP_VERSION`, and creates a Release with `PetMonitor-1.1.0-win64.zip`.

Run the **Build** workflow manually from the Actions tab for a test build; the zip is attached as an artifact.

## Layout

| Path | What it holds |
| --- | --- |
| `PetMonitor.pyw` | Entry point: single instance, `--check`, `--settings`, `--quit` |
| `pet_monitor/stage.py` | Shared loop: logic at 10 ticks/s, rendering up to 60 FPS |
| `pet_monitor/pet.py`, `core.py`, `draw.py` | One pet: movement, physics, drawing |
| `pet_monitor/species/` | Sprites, habits and lines for each species |
| `pet_monitor/interact.py` | Pets playing together |
| `pet_monitor/bubbles.py` | Speech bubbles (Pillow, layered windows) |
| `pet_monitor/fullscreen.py` | Full-screen app detection (auto hide) |
| `pet_monitor/applog.py` | Error log (`logs/pet-monitor.log`) |
| `pet_monitor/features/` | Add-ons: break reminder, toys, weather… |
| `pet_monitor/settings_ui.py` | Settings window |
| `pet_monitor/i18n.py` | Vietnamese / English strings |

## License

[MIT](LICENSE)
