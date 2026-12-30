# NB Player Free 1.8.0 — Windows desktop source project

A local multimedia player with an original dark forest-green Qt interface, a native
libmpv playback engine and FFmpeg recording/export tools. This is source code,
not a prebuilt Windows executable.

## License and release status

The original application source is GPL-3.0-only; see LICENSE.txt and COPYRIGHT.txt.
This source-only candidate contains no third-party native binaries, wheels,
compiled installer or media. Dependencies are obtained separately for local use.
The bundled binary distribution review is still pending; do not publish the
existing setup EXE yet. See THIRD_PARTY_NOTICES.txt and SOURCE_REQUIREMENTS.md.

## Quick start (Windows 10/11, 64-bit)

1. Extract this ZIP to a normal writable folder, e.g. `C:\NBirdPlayer`.
2. Install **Python 3.12, Windows installer (64-bit)** from
   https://www.python.org/downloads/ . Keep the Python launcher installed.
3. Double-click `setup.bat`, which creates a virtual environment and installs
   PySide6 and PyInstaller. Internet access is required for pip.
4. Download the native dependencies manually:
   - Open https://mpv.io/installation/ and follow its Windows build links.
     Look for a **64-bit libmpv development/shared-library** package (often called
     mpv-dev-x86_64). The standalone mpv.exe is not enough. Extract it with
     7-Zip (https://www.7-zip.org/) if necessary. Copy `libmpv-2.dll` (or
     `mpv-2.dll`) and any companion DLLs required by the build into the project's
     `bin` folder. Do not rename an unrelated DLL. Select an LGPL-compatible
     build if your planned distribution requires it.
   - Open https://ffmpeg.org/download.html and follow a Windows 64-bit build
     link, e.g. https://www.gyan.dev/ffmpeg/builds/ . Use a build with libx264,
     libx265, gdigrab and dshow (a full build is suitable). Copy
     `ffmpeg.exe` and `ffprobe.exe` from its bin folder into this project's
     bin folder. If the build uses shared DLLs, copy those too.
   - Keep copies of the dependency licenses. No third-party binary or media
     is embedded in this source ZIP.
5. Double-click `run.bat`. If libmpv fails to load, check that all DLLs are
   x64, not ARM64/32-bit, and required Microsoft Visual C++ runtime or build
   dependencies are installed. Use a trusted publisher's download.
6. Open a local MP4, MKV, AVI, MOV, WEBM, MP3 or other supported file.

Optional: VS Code from https://code.visualstudio.com/ to edit the source.
No paid development tool is required for this workflow.

### Build the Windows EXE

After startup works, double-click `build.bat`. It first runs the automated
tests, then invokes PyInstaller to make:

    dist\NBPlayer\NBPlayer.exe

Keep the entire dist\NBPlayer directory, including its _internal folder.
This is an unsigned portable application, not an installer; Windows may show
a warning. Build on Windows, not Linux. Test on a clean Windows PC before
sharing. Never bypass security warnings for an unknown executable.

## Using the player

| Action | Shortcut / control |
|---|---|
| Open local media | Ctrl+O / drag and drop |
| Volume / mute | Up, Down / M |
| Toggle playlist | Ctrl+L |
| Play or pause | Space |
| Seek back/forward five seconds | Left / Right |
| Fullscreen | F / Escape to exit |
| Always-on-top mini-player | Ctrl+M |
| Subtitle / audio tracks | Ctrl+U |
| Screenshot (PNG, with subtitles) | Ctrl+Shift+S |
| Start/stop an original-quality clip | Ctrl+R |
| Start/stop desktop capture | Ctrl+Shift+R |
| Equalizer | Equalizer → adjust ten bands ±12 dB → OK |
| Playlist | Open files; double-click a track; save/open M3U8 |

Playback automatically resumes from recently saved positions (every five seconds,
on track change, stop and close). Completed files reset near their end. History
is kept in the local Qt application-data folder as resume.json. Playlist files
use absolute local paths. Move/copy files manually if their locations change.
The application is intentionally local-only (no remote playlists or URL entry).

## Recording: which mode should I use?

### Original (recommended for extracting authorized movie scenes)

1. Open a local, non-DRM file you have permission to copy.
2. Shortly before your chosen scene, click **Start clip**, choose **Original**
   and confirm authorization. Keep playing. The button turns red.
3. Click **Stop & save clip** at the scene's end and choose a new MKV filename.
4. FFmpeg exports asynchronously. You may keep watching while it finishes.

This marks source timestamps and extracts existing compressed packets with
`-c copy`, rather than recording the monitor. The output preserves source
video resolution, codec, compressed audio and compatible embedded subtitle/
attachment streams; no new lossy video or audio encoding. Output is MKV to
accommodate common Blu-ray/WEB-DL codecs. On some sources non-MKV-compatible
streams cause the export to fail. It does not include externally added
subtitle files or the player's volume/EQ/speed changes. Tags, chapters, HDR
metadata, Dolby Vision and unusual streams may not survive every remux.

**Important:** Lossless seeking is keyframe-dependent; a clip can start earlier
or differ in duration from the requested interval. "Original" means no
re-encoding of copied streams, not exact frame boundaries, identical container
bytes, or improved quality. Seeking, stopping or changing files cancels a clip.

### Super quality

Choose **Super** to encode the source video with H.265 (libx265 CRF 16);
compatible audio and embedded subtitles are copied. It is a high-quality
lossy encode, not guaranteed better than the source or perfectly HDR-preserving.
It requires video; audio-only files should use Original. It can be much slower.

### HD / Full HD / 4K desktop screen recording (Windows only)

1. Click **Screen REC**. Choose max resolution (720p, 1080p or 2160p) and 30/60fps.
2. Optional: enter an exact DirectShow audio device name. Blank means silent.
   List available inputs from CMD in the project folder:

       bin\ffmpeg.exe -list_devices true -f dshow -i dummy

   To capture computer sound, a suitable loopback input such as Stereo Mix must
   be enabled and listed. This app doesn't automatically route Windows system
   audio, install a virtual cable, or configure microphone capture.
3. Confirm authorization and choose a new MKV destination.
4. **Screen recording captures the complete visible desktop**, not the original
   media stream. Close private windows/notifications before recording.
5. Click **Stop recording** or Ctrl+Shift+R to finish. Wait for the completion
   message; the app blocks closing while an export is in progress.

Capture uses Windows GDI desktop capture, H.264 CRF 16 with a fast software
preset. The selected resolution is an upper bound; source aspect ratio is
preserved and lower-resolution displays are not enlarged. Hardware, display
resolution, CPU, storage speed, driver and Windows settings affect performance.
Some hardware-accelerated surfaces may appear black. Protected content is not
supported; do not attempt to bypass DRM. Screen captures are not source-
quality WEB-DL, Blu-ray, HDR, lossless or guaranteed 4K/60fps. Use Original clip
mode for permitted source-quality scenes.

## Troubleshooting

- Playback fails: verify libmpv DLL and companion DLLs, matching architecture,
  codec support, Windows graphics driver, and media integrity.
- Large video stutters: try lower resolution; hardware decoding is requested
  with mpv's auto-safe setting, not guaranteed.
- Export fails: check ffmpeg.exe, free space, codec support, path permissions,
  and use a new filename (exports never overwrite existing files).
- Silent desktop recording: choose a valid DirectShow system audio input.
- Mini-player: Ctrl+M restores normal layout. Some native video/window
  configurations may need driver-specific testing.
- For the best capture of licensed source media, use Original rather than
  desktop screen recording; the source must itself contain the desired quality.

## Development and tests

    .venv\Scripts\python.exe -m unittest discover -s tests -v
    .venv\Scripts\python.exe -m compileall -q main.py nbird

On a non-Windows machine with Python and FFmpeg available use
`python -m unittest discover -s tests -v`. Integration tests build their own
test patterns and test tone; no third-party media is needed. If FFmpeg isn't
on PATH, its integration tests are skipped. See TEST_REPORT.md for the actual
environment results and Windows manual QA checklist.

The engine module binds libmpv's C API using ctypes, so python-mpv is not
required. Qt runs the interface, reads playback events/properties and controls
the engine. FFmpeg is launched through QProcess without a shell.

## Distribution

PySide6/Qt, mpv and FFmpeg have licensing requirements that vary by chosen
build and enabled libraries; FFmpeg builds containing libx264/libx265 may
be GPL. Before releasing a commercial or public package, review all dependency
licenses, supply required notices and offer corresponding source where required.
This source ZIP makes no claim of public distribution clearance. Installer build scripts are included, but no compiled installer, code-signing
certificate, DRM support or automatic updating is included.
