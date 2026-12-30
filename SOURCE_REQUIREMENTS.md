# NB Player Free 1.8.0 — corresponding source tracker

**NOT READY FOR PUBLIC BINARY DISTRIBUTION.** This tracker records
known evidence and open tasks. It is not a source offer or a claim
of complete corresponding source.

## Confirmed or identified upstream references

| Component | Evidence | Candidate source or build reference |
|---|---|---|
| FFmpeg | 9.1 Gyan Full; GPL and version3 enabled | https://github.com/FFmpeg/FFmpeg/commit/74e4393595 |
| FFmpeg packaging | Gyan release 9.1, dated 2026-11-20 | https://www.gyan.dev/ffmpeg/builds/ |
| mpv | DLL v0.42.0-5-g55d3feb45; matching archive | https://github.com/mpv-player/mpv/commit/55d3feb45c |
| mpv Windows build scripts | Shinchiro release 20261108, build repository commit bda10a2 (short identifier) | https://github.com/shinchiro/mpv-winbuild-cmake/releases/tag/20261108 |
| libmpv binary archive reference | x64 non-v3 variant (v3 in a filename denotes a CPU target, not the GPL version) | https://sourceforge.net/projects/mpv-player-windows/files/libmpv/mpv-dev-x86_64-20261108-git-55d3feb45c.7z/ |
| Qt / PySide6 / Shiboken | PySide6/Shiboken 6.12.1, Pdf/WebEngine 6.12.1.140 in build environment | https://code.qt.io/ |
| Python | 3.12.10 reported by build environment; runtime notices pending | https://www.python.org/downloads/release/python-31210/ |
| NSIS | 3.13 seen previously | https://nsis.sourceforge.io/Download/ |

Expected SHA-256 for the identified Shinchiro archive, published by
SourceForge: 7c147cb7ceaba717414e782ef4398de728f679db6e86daaa8aeb175670cb7994.
The restored archive matched this value in the user's audit. Verify the
installed DLL against the extracted archive copy. The archive name alone is insufficient.

## Required before public installer release

1. Preserve exact upstream archives, hashes, build configurations and
   copyright/license notices. Audit the actual final dist/NBPlayer tree.
2. Obtain full corresponding source for the shipped GPL-covered works
   including modifications, exact required dependency sources, and build
   and installation scripts as required. Upstream repository links alone
   do not establish that the complete source is available.
3. Verify FFmpeg and FFprobe build/source correspondence and all statically
   linked components. Obtain exact dependency source and build recipe
   from the distributor where necessary. Do the same for libmpv.
4. Audit the Qt/PySide6, Shiboken, Python and other files actually shipped.
   Collect applicable source and notice materials. Preserve LGPL library
   replacement/relinking rights, where the LGPL applies.
5. Publish NB Player's actual corresponding application source (Python
   files, build scripts, required assets, configuration, installer source,
   dependency versions and build instructions) with its GPL-3.0-only license.
   Review every included asset for distribution rights.
6. Under GPLv3 section 6(d), when offering the installer for download,
   offer equivalent access to corresponding source without an additional
   charge, with clear directions alongside the binary. If hosted
   elsewhere, ensure required source remains available.
7. Finalize THIRD_PARTY_NOTICES.txt with exact details and complete
   license texts, then place finalized materials in the installer kit's
   release-notices folder and rebuild. Review generated installer contents.
8. Verify compatibility across licenses. Separately consider relevant
   codec patent, distribution, and branding issues where applicable.
9. Finish clean Windows testing, verify checksum and publish a GitHub
   draft release only after all required items are complete.

References:
- https://www.gnu.org/licenses/gpl-3.0.html (particularly sections 4–6)
- https://ffmpeg.org/legal.html
- https://github.com/mpv-player/mpv/blob/master/Copyright
- https://doc.qt.io/qtforpython-6/overviews/qtdoc-lgpl.html

If exact third-party corresponding source cannot be obtained, do not
publish the bundled binary; use verified replacement builds or consider
a separately reviewed source-only release. This is an audit checklist,
not legal clearance.
