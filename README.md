# SideNote v1.3 — Obsidian Signature

A quiet, offline Windows desktop notepad. No dashboard, no permanent sidebar.

A first run with no saved notes shows only a small plus handle. Clicking
plus creates a note and its permanent Obsidian Signature edge tab. Hover
over a note tab to expand its title and slide out that single note. Move
away and the note slides back while its tab returns to compact size.
Hovering over plus has no note-reveal action. Existing saved notes are
restored at startup, including their tabs; nothing opens automatically.
Editing holds the active note open until focus is lost or Escape is pressed.

## Install or upgrade

Windows 10/11, Python 3.10–3.13.

**If you installed any earlier SideNote version:** quit the old app using its system
tray menu first. Extract this ZIP to a separate folder and launch the new
version. SideNote uses the same app-data directory, so your existing notes,
text, order, and edge preferences are retained. Old pastel colours are mapped
to their matching metallic themes. The old starter note is preserved if it
exists; only new installations start empty.

1. Extract the ZIP (do not run from inside the compressed folder).
2. Open the extracted SideNote folder.
3. Double-click `start.bat` (Windows may display it as **start**).
4. Approve the dependency installation if prompted.

Alternatively, in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m sidenote
```

### Controls

| Action | How |
|---|---|
| Create note | Click the small + tab |
| Expand title | Hover over an individual tab |
| Reveal one note | Hover over its colour-matched tab for 150 ms |
| Dismiss | Move outside the note/tab region; 350 ms delay, then the note slides out and the tab returns to compact width |
| Edit | Click title or body; remains open while editor has focus |
| Explicit switch | Click another tab (even while editing) |
| Dismiss while editing | Press Escape or switch to another application |
| Recolour | Note ⋯ → Theme → select one of eight themes |
| Change tab icon | Note ⋯ → Tab icon → Note, Study, Ideas or Tasks |
| Reorder | Note ⋯ → Move tab up/down |
| Delete | Note ⋯ → Delete note; confirms if note is not empty |
| More notes than fit | Scroll on any edge tab, or use the tray menu's Previous/Next |
| Move entire tab group | Drag the + tab vertically |
| Left or right edge | Right-click a tab or open tray menu |
| Exit | Tray menu → Quit SideNote |

Only one note is open at a time. Created note tabs stay visible, up to the number that fits on screen. If you hover another note while actively
editing, the active editor stays visible; clicking the other tab explicitly
switches. Switching slides the current note away before revealing the next.
A lightweight 50 ms monitor runs only while a note is open. The upper tab width is 148 logical pixels, the condensed tab is 28 × 44, the plus handle is 30 × 38, and the note window is up to 340 × 220. The extra width accommodates the icon and colour accent.

### Themes

Obsidian Black (default), Midnight Sapphire, Forest Emerald, Vintage Burgundy,
Brushed Champagne, Titanium Silver, Smoked Amethyst, Burnished Bronze.

The app uses native Qt windows, static metallic gradients, contrast-aware text,
12 px rounded surfaces, subtle borders and a soft shadow. No live desktop blur,
browser engine, server or account is needed.

## Build a Windows executable

From the extracted project directory on Windows:

```powershell
.\build.ps1
```

Or use the equivalent manual commands if local scripts cannot run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --onedir --name SideNote --icon assets/sidenote.ico run_sidenote.py
```

Run `dist\SideNote\SideNote.exe`. Keep the entire folder with its DLLs intact.
The script also builds a portable ZIP, copies documentation and attempts to
collect installed dependency licence notices. The executable is unsigned.
No administrator rights are needed for app setup.

The GitHub Actions workflow in this project can build and test the Windows
package in a GitHub repository. It has not yet been run on GitHub.

## Privacy and migration

Notes remain local, in Qt's app-data directory (typically
`%LOCALAPPDATA%\SideNote\SideNote\notes.json`). Data is plain text, not encrypted.
Edits are autosaved after 300 ms and written using atomic file replacement.
If v1.0 data is present, v1.3 reads and maps the colours in memory. On the
first modified save, it preserves the original version-1 JSON in
`notes.v1-backup.json` alongside the new version-2 file. A damaged or
unsupported file is not silently overwritten.

To revert to v1.0, quit v1.3 and back up the current notes file first.
Restore a copy of the original backup as `notes.json` before launching v1.0.
This restores the pre-upgrade state, not the edits made after upgrading.
Keep the version-2 file for recovery of newer notes.

## Development

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- `sidenote/model.py` — compatibility, ordering, atomic persistence.
- `sidenote/themes.py` — eight named themes and legacy mappings.
- `sidenote/layout.py` — independent edge tabs and geometry.
- `sidenote/app.py` — native Qt windows, animations, interaction and tray.
- `tests/` — model, layout and offscreen Qt tests.
- `start.bat`, `build.ps1` — Windows launch and packaging.
- `.github/workflows/windows.yml` — native Windows CI.
- `TESTING.md` — verification and manual Windows acceptance checklist.

MIT-licensed application source; third-party components have their own licences.
See [THIRD_PARTY.md](THIRD_PARTY.md) before redistributing binaries.

## Limitations

Primary display only. Native Windows compositor behaviour (window z-order,
full-screen compatibility, mouse/focus routing, actual tray interactions,
DPI scaling and adjacent monitor edges) still requires physical Windows
testing. No benchmarked RAM/CPU claim. A precompiled Windows EXE is not
included; the packaging scripts are provided.
