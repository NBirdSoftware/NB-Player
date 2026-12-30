@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (echo Run setup.bat first. & pause & exit /b 1)
if not exist "bin\libmpv-2.dll" if not exist "bin\mpv-2.dll" (echo Missing 64-bit libmpv DLL in bin. See README. & pause & exit /b 1)
if not exist "bin\ffmpeg.exe" (echo Missing ffmpeg.exe in bin. See README. & pause & exit /b 1)
set "PATH=%CD%\bin;%PATH%"
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onedir --name NBPlayer --add-data "bin;bin" --add-data "assets;assets" --icon "assets\nbird.ico" main.py
if errorlevel 1 goto fail
echo.
echo Build created dist\NBPlayer\NBPlayer.exe
echo Keep the entire dist\NBPlayer folder together, including _internal.
pause
exit /b 0
:fail
echo Build failed. Review the errors above.
pause
exit /b 1
