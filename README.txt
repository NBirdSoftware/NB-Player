NB PLAYER · 1.8.0 · WINDOWS INSTALLER BUILD KIT

PRIVATE TEST BUILD FIRST. This is the installer source, not a compiled
Windows installer. Your existing v1.8 application and media features
are unchanged. No new player dependencies are installed.

1. Close NB Player. Make sure v1.8 update was applied.
2. Run the original player's build.bat and verify that
   dist\NBPlayer\NBPlayer.exe opens and plays your own media.
3. Download and install NSIS 3 from https://nsis.sourceforge.io/Download/
   (free, including commercial use: https://nsis.sourceforge.io/License).
4. Extract this ZIP and copy the entire NB_Player_Installer_Kit folder
   INSIDE the original project, beside build.bat, run.bat, and dist.
5. Double-click BUILD_INSTALLER.bat in the kit folder.
6. Find NBPlayer-1.8.0-Setup-x64.exe and SHA256.txt in the kit folder.
   Test on your computer first. Do not publish it yet.
7. Copy the installer to another clean Windows 10/11 x64 test PC.
   It should not need a separate Python, mpv, or FFmpeg installation.
   Test every item in RELEASE_CHECKLIST.txt.
8. Complete the third-party license/source review with the actual DLLs,
   notices and corresponding sources. Put required notices in
   release-notices and rerun BUILD_INSTALLER.bat before public release.

Installer features:
- Modern setup wizard and approved NB Player application icon.
- Per-user installation under LocalAppData\Programs\NBPlayer.
- Start Menu shortcuts, optional desktop shortcut, launch at finish.
- Registers supported file types for Windows Open with. It deliberately
  does not replace the user's default media player. If Windows doesn't
  immediately display the entry, browse to the installed NBPlayer.exe.
- Uninstall through Windows Settings > Apps. Close the app first.
  Uninstall removes packaged files, not playback history or media.
- For an update, uninstall an older installer-based version first.
  The original development/project folder is unaffected.

WARNING: This is an unsigned installer. Windows may warn or block it.
Do not ask users to disable their security protections. Verify the
download source and hash; signing can be considered later.

PUBLISHING AFTER COMPLIANCE AND TESTING
Create a GitHub account at https://github.com/ and a repository named
NB-Player. Start private while preparing, then make it public only
when ready. Add the complete approved source, build instructions,
license notices and exact corresponding dependency source as required
by licenses. Do not upload personal videos, history, secrets, .venv,
or backup folders. GitHub's automatic source ZIP is not a substitute
for missing third-party corresponding source.

Open Releases > Draft a new release. Tag: v1.8.0. Title:
NB Player Free 1.8.0. Attach the final setup EXE, SHA256.txt, and
required source/notice files. Use RELEASE_NOTES.md as a starting point.
Mark pre-release for early community testing. Review, then publish.
Share the GitHub Release page link with friends and on social media.
Official guide:
https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository
