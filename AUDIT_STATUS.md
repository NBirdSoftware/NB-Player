# Release verification status — 2026-12-30

The user-supplied Windows audit confirms:
- Python runtime 3.12.10, AMD64.
- FFmpeg and FFprobe 9.1 Gyan Full, GPL v3 or later.
- The project and built media-engine hashes match.
- Shinchiro libmpv archive SHA-256 matches SourceForge.
- PySide6 6.12.1; PyInstaller 6.22.3.

Pending: exact corresponding source/build materials for FFmpeg and libmpv
including linked dependencies; archive DLL-to-project comparison; complete
Qt/Python/runtime notices and sources; final Windows installer QA. The public
binary is NOT cleared. This source-only candidate is assembled from the
original source and cumulative v1.8 update in the workspace. Compare against
any local changes before publication. It includes no native binary files.

Upstream references:
- https://www.gyan.dev/ffmpeg/builds/
- https://github.com/shinchiro/mpv-winbuild-cmake/releases/tag/20261108
- https://pypi.org/project/PySide6/6.12.1/
- https://www.gnu.org/licenses/gpl-3.0.html
