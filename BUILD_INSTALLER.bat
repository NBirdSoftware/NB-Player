@echo off
setlocal
cd /d "%~dp0"
if not exist "..\.venv\Scripts\python.exe" (
 echo Place this entire folder inside your original NBirdPlayer project.
 goto fail
)
set "NSIS="
for %%P in ("%ProgramFiles(x86)%\NSIS\makensis.exe" "%ProgramFiles%\NSIS\makensis.exe" "%LOCALAPPDATA%\NSIS\makensis.exe") do if exist "%%~P" set "NSIS=%%~P"
if not defined NSIS for /f "delims=" %%P in ('where makensis.exe 2^>nul') do if not defined NSIS set "NSIS=%%P"
if not defined NSIS (
 echo Install NSIS 3 from https://nsis.sourceforge.io/Download
 goto fail
)
"..\.venv\Scripts\python.exe" prepare_installer.py
if errorlevel 1 goto fail
if exist "NBPlayer-1.8.0-Setup-x64.exe" del "NBPlayer-1.8.0-Setup-x64.exe"
if exist "NBPlayer-1.8.0-Setup-x64.exe" goto fail
"%NSIS%" NBPlayer.nsi
if errorlevel 1 goto fail
if not exist "NBPlayer-1.8.0-Setup-x64.exe" goto fail
certutil -hashfile "NBPlayer-1.8.0-Setup-x64.exe" SHA256 > "SHA256.txt"
if errorlevel 1 goto fail
echo.
echo Installer created: %CD%\NBPlayer-1.8.0-Setup-x64.exe
echo Private test build. Complete RELEASE_CHECKLIST.txt before publishing.
pause
exit /b 0
:fail
echo Build failed. Send a screenshot of this window.
pause
exit /b 1
