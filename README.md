# BroReels

### Create short vertical videos locally — no cloud, no API key.

BroReels is an early-stage Windows desktop video composition tool with three scenes, animated captions, transitions and optional audio. It is designed for creators with modest hardware and for workflows that keep source media on the local machine.

**Current release:** 0.1.0 (early preview). The renderer is FFmpeg-based, not a text-to-video AI model.

## Features

- Import local photos, video clips and audio.
- Three scene timeline, automatic text layout and crossfades.
- Vertical MP4 export at 720p, 1080p or 2160p (4K output), H.264/AAC.
- Local processing; no sign-in or paid API for rendering.
- Built-in procedural sample footage and an original instrumental track.
- Avoids overwriting input media and existing output files.

## Quick start (Windows)

1. Install Python 3.10+ with Tkinter and FFmpeg with libass and libx264.
2. Download the repository as ZIP, extract it, and open START.cmd. If FFmpeg is not on PATH, select ffmpeg.exe when prompted.
3. Choose a scene preset or your own local files, edit the captions and click Save MP4.

For a command-line demo:

```shell
python studio.py --render intro --out Demo.mp4
```

The optional --ffmpeg parameter takes a path to FFmpeg. Output resolution is selected in the desktop UI. 4K export is not AI upscaling.

## Repository map

- engine.py — caption layout, FFmpeg arguments, previews and export.
- studio.py — desktop UI and command-line interface.
- media/ — locally generated demonstration assets.
- source/ — procedural background and audio generators.
- fonts/ — redistributable font files with their respective OFL licenses.
- START.cmd — Windows launcher.

## Contributing

This is a new project, not an established community. Bug reports, small reproducible test cases, accessibility improvements and suggestions for lower-memory rendering are welcome. Please do not include private client footage or credentials in issues.

## License

Original BroReels code and generated demonstration assets: MIT. The bundled fonts retain their SIL Open Font License terms in fonts/. Python and FFmpeg are external dependencies and are not distributed in this repository.

## Roadmap

- Improve memory usage and cross-platform testing.
- Expand input validation and cover renderer edge cases.
- Improve accessible keyboard navigation and documentation.
- Add reproducible automated export tests.
