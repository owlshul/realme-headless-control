@echo off
setlocal
python "%~dp0boot_phone.py" %*
if errorlevel 1 (
    echo.
    echo [!] Make sure Python 3 and Android platform-tools ^(adb.exe / fastboot.exe^) are installed.
    pause
)
