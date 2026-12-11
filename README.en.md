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
- **Claude Code link (optional):** the main pet reacts to what Claude is doing: thinks while you ask,
  types while Claude edits, cheers when tests pass, worries when a build breaks. See
  [Connect to Claude Code](#connect-to-claude-code).
- **Multiple monitors:** a pet lives on the monitor it stands on and sometimes walks over to the next one.
- **Each pet its own way:** reorder, pick the main pet, and turn window climbing, cursor chasing, typing… on or
  off per pet.
- **Stays out of the way:** hides on the monitor where a game, video or slideshow is full screen; stays quiet
  while you type; follows Windows Do not disturb and your own quiet hours (silent or hidden); opens at sign-in
  only if you say yes (asked once, on first launch).
- **Settings window** with instant apply and full keyboard use; Vietnamese / English; up to 60 FPS; system tray
  icon; tells you about new versions.

![Settings window](designs/settings_en.png)

## Install

1. Download `PetMonitor-<version>-setup.exe` from [Releases](../../releases) and run it. No admin rights
   needed; uninstall from **Settings > Apps > Pet Monitor**. Prefer no installer? Get the `-win64.zip`, unzip it
   and run `PetMonitor.exe`.
2. Right-click a pet or the tray icon → **Settings**.

**Windows says "Windows protected your PC"?** The files are not code-signed (signing certificates cost a yearly
fee), so SmartScreen warns about any new app few people have downloaded yet. Click **More info → Run anyway**.
To make sure the file is the one built on GitHub, compare its SHA-256 with `SHA256SUMS.txt` in the Release:

```powershell
Get-FileHash .\PetMonitor-<version>-setup.exe -Algorithm SHA256
```

Settings and pet state live in `%APPDATA%\PetMonitor`. If something goes wrong, the error log is
`%APPDATA%\PetMonitor\logs\pet-monitor.log` (or Settings → **Error log**); a feature that fails tells you
through the main pet and turns itself off while the rest keeps running.

## Connect to Claude Code

Settings → **Claude & weather** → **Add hooks** (or run `PetMonitor.exe --setup-claude-hook`), then restart
Claude Code. Pet Monitor adds a few hooks to `~/.claude/settings.json` (the old file is copied to
`settings.json.bak-<time>` first). To undo: **Remove hooks**, or `PetMonitor.exe --setup-claude-hook --remove`.
Add `--dry-run` to preview without changing anything.

The hook runs after each thing Claude finishes and writes `%APPDATA%\PetMonitor\desktop-state.json` for the
main pet to react to. If you use the `pet-cat` mod you do not need the hooks.

## Privacy

Pet Monitor goes online only for what you turn on: weather (Open-Meteo, sends your city name) and new-version
checks (asks `api.github.com` once a day, sends nothing about you; turn off in Settings → General).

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

Run the tests (they open a few windows while running; data stays in a temp folder):

```powershell
.venv\Scripts\python tests\run_all.py
```

Other switches: `--settings` opens the settings window of the running app, `--quit` closes it.

## Build

```powershell
.\build.ps1 -DryRun     # print the steps only
.\build.ps1             # build into dist\PetMonitor
.\build.ps1 -Install    # build, then install to %LOCALAPPDATA%\Programs\PetMonitor (old copy moved to a backup folder)
```

## Release a new version

1. Bump `APP_VERSION` in `pet_monitor/store.py`, e.g. `"1.2.0"`, and commit.
2. Tag and push: `git tag -a v1.2.0 -m "Pet Monitor 1.2.0"`, then `git push origin v1.2.0`.
3. GitHub Actions (`.github/workflows/release.yml`) builds `PetMonitor.exe` on Windows, checks that the tag
   matches `APP_VERSION`, and creates a Release with the `-setup.exe` installer, the `-win64.zip` and `SHA256SUMS.txt`.

Run the **Build** workflow manually from the Actions tab for a test build; the files are attached as
artifacts. Every build runs the tests (`tests/run_all.py`) and a silent install / uninstall of the installer first.
Note changes in [CHANGELOG.md](CHANGELOG.md).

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
| `pet_monitor/quiet.py` | Do not disturb: typing, Windows, quiet hours |
| `pet_monitor/applog.py` | Error log (`logs/pet-monitor.log`) |
| `pet_monitor/claude_hook.py` | Claude Code hooks (state writer, install / remove in settings.json) |
| `pet_monitor/updates.py` | New-version check (GitHub Releases) |
| `pet_monitor/dialogs.py` | Dialogs in the Settings style |
| `installer/PetMonitor.iss` | Inno Setup installer |
| `tests/` | Test suite (`run_all.py`) |
| `pet_monitor/features/` | Add-ons: break reminder, toys, weather… |
| `pet_monitor/settings_ui.py` | Settings window |
| `pet_monitor/i18n.py` | Vietnamese / English strings |

## License

[MIT](LICENSE)
