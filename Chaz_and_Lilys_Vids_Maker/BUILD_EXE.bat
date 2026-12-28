@echo off
cd /d "%~dp0"
echo Installing build requirements...
py -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Building Chaz and Lily\x27s Vids Maker.exe...
py -m PyInstaller --noconfirm --clean --windowed --name "Chaz and Lilys Vids Maker" main.py
if errorlevel 1 goto failed
echo.
echo BUILD COMPLETE!
echo Your EXE is in the dist folder.
pause
exit /b 0
:failed
echo Build failed. Check the messages above.
pause
exit /b 1
