# Retro em movimento

**Turn your Google Maps Timeline into a video of your year.** An animated map with distance, flights, countries and cities, in the vertical format used by stories. The name is Portuguese for "recap in motion".

Created by [João Vitor Martins](https://mrtinsjoao.com) · [Guia completo em português](README.pt-BR.md)

<p align="center">
  <img src="docs/demo.gif" width="270" alt="The route is drawn on the map while the kilometre counter goes up">
  &nbsp;&nbsp;
  <img src="docs/final.png" width="270" alt="Closing frame with the map of the whole year, flights, countries and laps of the Earth">
</p>

<p align="center"><em>The traveller in the example does not exist: the trips are invented.</em></p>

- **Everything runs on your computer.** The program does not send your location anywhere.
- **No coding needed.** Open the folder in Claude Code, Antigravity or another agent and ask for the video.
- **Ready to post:** an `.mp4` of up to 60 seconds and a `.png` with the closing summary.

## Step 1: export your Timeline

Export **from your phone**. Google keeps the Timeline on the device, and it is [not available in Maps on a computer](https://support.google.com/maps/answer/6258979?hl=en).

- **Android:** phone **Settings** (not the ones in Maps) → **Location** → **Location services** → **Timeline** → **Export Timeline data** → **Continue** → **Save**.
- **iPhone:** Google Maps → profile picture → **Settings** → **Location & Privacy** (or **Personal content**) → **Export Timeline data** → **Save to Files**.

Menu names change now and then; if you get lost, see [Google's help page](https://support.google.com/maps/answer/6258979?hl=en).

**Move the file to your computer** by cable, AirDrop, or your own Google Drive or iCloud. It is a `.json` that shows where you live and where you have been: **do not send it to groups or publish it**.

If your Timeline is empty, it was probably never turned on: it is off by default and cannot rebuild the past. If you changed phones and had a backup, open **Your Timeline** in Google Maps and tap the cloud icon to restore it.

## Step 2: make the video

### With Claude Code, Antigravity or another agent (recommended)

1. Download this repository: green **Code** button → **Download ZIP**, and unzip it. Or clone it with git.
2. Put your `.json` inside the **`data`** folder.
3. Open the folder in the agent and ask:

> Make my 2026 recap from the file in data/. Follow AGENTS.md.

In Claude Code you can also type `/retro`. The agent installs what is missing, shows you a summary to check, asks whether to change anything and makes the video.

### From the terminal

Needs [Python](https://www.python.org/downloads/) 3.10 or newer.

```bash
# macOS and Linux
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m retro --year 2026
```

```powershell
# Windows
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m retro --year 2026
```

The video and the picture are saved in `output`. To see the result before exporting your data, use `--demo`.

## Step 3: make it yours

Ask the agent in your own words ("use the light theme", "remove the name of city X") or use the options:

| Option | What it does | Example |
|---|---|---|
| `--year` | The year. Without it, the latest in the file | `--year 2024` |
| `--from` and `--to` | Any period, such as one trip | `--from 2026-07-01 --to 2026-07-20` |
| `--layout` | `panel` (default), with the map in a frame, or `full`, with a full-screen map | `--layout full` |
| `--theme` | Colours: `classic`, `night`, `paper` or `aurora` | `--theme paper` |
| `--lang` | Language of the video: `en` (default), `pt` or `es` | `--lang es` |
| `--title` | Text at the top | `--title "around the world"` |
| `--duration` | Maximum length in seconds | `--duration 30` |
| `--hide` | Does not write the name of a place | `--hide "Olinda"` |
| `--rename` | Changes the name of a place | `--rename "Vila Nova de Gaia=Porto"` |
| `--place` | Adds a place to the map | `--place "Jericoacoara=-2.80,-40.51"` |
| `--drop-country` | Leaves a country out of the count | `--drop-country "Panama"` |
| `--summary` | Only shows the numbers, without a video | |
| `--preview` | Draws a single frame, at the chosen second | `--preview 20` |

<p align="center"><img src="docs/themes.png" width="720" alt="Panel layout in the classic, paper and aurora themes, and the full layout in the night theme"></p>

The video has no sound, so you can pick the music on Instagram, TikTok or LinkedIn.

## Privacy

- **Your home does not appear.** Home, work and every long stay are drawn at the city centre, never at the address, and the map never gets close enough to show streets.
- **Your file is not committed by accident.** `.gitignore` blocks the `data` folder and every `.json`.
- **If you use an AI agent, whatever it reads goes to its provider.** This project tells the agent never to open your file and to read only the summary: cities, countries, period and totals. If you would rather not share even that, use the terminal.
- **The video tells where you were and when.** Watch it before posting and use `--hide` where needed. It removes the name, but the route stays on the map.

## Where the numbers come from

Distances are approximate.

- **Roads:** the sum of the GPS points. Google sometimes records only part of a long drive, so the total can be higher than Google's.
- **Flights:** the shortest line between the airports. Flights Google did not recognise are inferred from distance and speed.
- **Countries:** those with at least 2 hours outside a connection. The others are listed in the summary as brief stops.
- **Cities:** the nearest known city. Small places may have no name; use `--place`.

## Common problems

| Message or symptom | What to do |
|---|---|
| "This is an old Google Takeout file" | Export again from the phone, as in step 1 |
| "…the export may be incomplete" | Export again and wait for it to finish before copying |
| The computer freezes or runs out of memory | Use `--workers 2` |
| "A system library is missing" (Linux server or WSL) | Run `sudo apt install libegl1 libgl1` |
| Installation fails on a Mac with an Intel chip | The graphics library has no recent version for those Macs; use another computer |

## Contributing

Ideas, fixes and new themes are welcome. A theme is a block of colours in [`retro/themes.py`](retro/themes.py). To run the tests: `pip install pytest` and `python -m pytest`. **Never attach your Timeline to an issue**; reproduce the problem with `--demo`.

## Licence and credits

Created by [João Vitor Martins](https://mrtinsjoao.com) ([@mrtinsjoao](https://github.com/mrtinsjoao)). If you build on it, keep the copyright notice from the licence.

Code under the [MIT licence](LICENSE): use it, change it, share it. Map: [Natural Earth](https://www.naturalearthdata.com/) (public domain). Fonts: [Inter](https://github.com/rsms/inter) and [Barlow](https://github.com/jpt/barlow) (SIL OFL). Icons: [Material Icons](https://github.com/google/material-design-icons) (Apache 2.0).

Independent project, not affiliated with Google.
