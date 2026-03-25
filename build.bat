@echo off
title HabitTracker Build
echo ================================================
echo  HabitTracker - Building .exe
echo ================================================
echo.

:: Step 1 — Install / upgrade dependencies
echo [1/3] Installing dependencies...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: pip install failed. Make sure Python is on your PATH.
    pause
    exit /b 1
)

:: Step 2 — Build with PyInstaller
echo [2/3] Building executable...
pyinstaller ^
    --name "HabitTracker" ^
    --windowed ^
    --onedir ^
    --collect-all customtkinter ^
    --collect-all matplotlib ^
    --hidden-import matplotlib.backends.backend_tkagg ^
    --hidden-import PIL._tkinter_finder ^
    --noconfirm ^
    main.py

if errorlevel 1 (
    echo ERROR: PyInstaller build failed.
    pause
    exit /b 1
)

:: Step 3 — Done
echo.
echo [3/3] Build complete!
echo.
echo  Executable:  dist\HabitTracker\HabitTracker.exe
echo  Folder:      dist\HabitTracker\
echo.
echo  To run:  dist\HabitTracker\HabitTracker.exe
echo ================================================
pause
