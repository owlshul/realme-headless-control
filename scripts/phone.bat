@echo off
setlocal
python "%~dp0phone.py" %*
if errorlevel 1 (
    echo.
    echo [!] Make sure Python 3 and Android platform-tools ^(adb.exe^) are installed.
    pause
)
