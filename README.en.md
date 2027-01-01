# Retro em movimento

**Turn your Google Maps Timeline into a video of your year.** An animated map with distance, flights, countries and cities, in the vertical format used by stories.

[Versão em português](README.md)

<p align="center"><img src="docs/demo.gif" width="270" alt="A plane travels across the map while the kilometre counter goes up"></p>

<p align="center"><em>The traveller in the example does not exist: the trips are invented.</em></p>

## 1. Export your Timeline

Export **from your phone**. Google keeps the Timeline on the device, so it is not available in Maps on a computer.

- **Android:** phone **Settings** → **Location** → **Location services** → **Timeline** → **Export Timeline data** → **Continue** → **Save**.
- **iPhone:** Google Maps → profile picture → **Settings** → **Location & Privacy** (or **Personal content**) → **Export Timeline data** → **Save to Files**.

Menu names change now and then; see [Google's help page](https://support.google.com/maps/answer/6258979?hl=en). Copy the `.json` to your computer. It shows where you live, so do not share it.

## 2. Make the video

Download this repository, put the `.json` in the `data` folder, open the folder in Claude Code, Antigravity or another agent and ask:

> Make my 2026 recap in English from the file in data/. Follow AGENTS.md.

Or use the terminal, with Python 3.10 or newer:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt       # Windows: .venv\Scripts\pip
.venv/bin/python -m retro --year 2026 --lang en # Windows: .venv\Scripts\python
```

The `.mp4` and the closing `.png` are saved in `output`. Try `--demo` to see it without your own data, and `--help` for every option: period, layout, theme, language, title, length, and hiding or renaming places.

## Privacy

- Everything runs on your computer; the program sends nothing anywhere.
- Home, work and long stays are drawn at the city centre, never at the address, and the map never gets close enough to show streets.
- `.gitignore` blocks `data` and every `.json`, so your file is not committed by accident.
- **If you use an AI agent, whatever it reads goes to its provider.** This project tells the agent never to open your file, only the printed summary (cities, countries, period and totals). Use the terminal if you would rather not share even that.
- The video shows where you were and when. Watch it before posting.

Distances are approximate. Code under the [MIT licence](LICENSE). Map by Natural Earth (public domain), Inter and Barlow fonts (SIL OFL), Material Icons (Apache 2.0). Not affiliated with Google.
