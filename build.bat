@echo off
cd /d "%~dp0"
python -m venv .venv || goto fail
call .venv\Scripts\activate.bat
python -m pip install -U -r requirements.txt || goto fail
pyinstaller --noconfirm --onefile --windowed --name Crate --icon icon.ico --add-data "static;static" --collect-all yt_dlp --collect-all yt_dlp_ejs app.py || goto fail
where deno >nul 2>nul || winget install -e --id DenoLand.Deno
echo.
echo Done. Your app is dist\Crate.exe
pause
exit /b 0
:fail
echo Build failed. See the message above.
pause
exit /b 1
