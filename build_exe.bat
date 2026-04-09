@echo off
setlocal

rem Build the Windows executable for Window Sound.
rem Prefer onedir over onefile to keep startup lighter.

cd /d "%~dp0"

if not exist ".venv" (
    echo [INFO] Creating .venv with uv.
    uv venv || goto :error
)

echo [INFO] Syncing dependencies.
uv sync || goto :error

echo [INFO] Removing previous build outputs.
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "WindowSound.spec" del /q "WindowSound.spec"

echo [INFO] Running PyInstaller onedir build.
uv run --with pyinstaller pyinstaller ^
  --noconfirm ^
  --clean ^
  --onedir ^
  --windowed ^
  --name WindowSound ^
  --contents-directory . ^
  --collect-submodules pycaw ^
  --collect-submodules comtypes ^
  --exclude-module unittest ^
  --exclude-module test ^
  --exclude-module tests ^
  --exclude-module pydoc ^
  --exclude-module idlelib ^
  --exclude-module tkinter.test ^
  window_sound.py || goto :error

echo.
echo [DONE] Executable created at:
echo        %CD%\dist\WindowSound\WindowSound.exe
exit /b 0

:error
echo.
echo [ERROR] Build failed.
exit /b 1
