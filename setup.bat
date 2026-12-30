@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1 || (echo Install Python 3.12 64-bit from python.org first. & pause & exit /b 1)
py -3.12 -c "import struct; assert struct.calcsize('P') == 8" || (echo Python 3.12 64-bit is required. & pause & exit /b 1)
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
if not exist "bin\libmpv-2.dll" if not exist "bin\mpv-2.dll" echo WARNING: Install 64-bit libmpv DLL in bin - see README.
if not exist "bin\ffmpeg.exe" echo WARNING: Install ffmpeg.exe in bin or PATH - see README.
echo.
echo Python setup complete. Read README.md for native binaries. Then use run.bat.
pause
exit /b 0
:fail
echo Setup failed. Check Python and your internet connection.
pause
exit /b 1
