@echo off
echo ========================================
echo   wiwbot - Build executable
echo ========================================
echo.

pip install -r requirements.txt
echo.

pyinstaller --noconfirm --onedir --windowed --name "wiwbot" ^
  --add-data "bot_state.db;." ^
  --hidden-import=MetaTrader5 ^
  --hidden-import=customtkinter ^
  --hidden-import=pandas ^
  --hidden-import=numpy ^
  main.py

echo.
echo Build termine. Executable dans : dist\wiwbot\wiwbot.exe
pause
