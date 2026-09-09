@echo off
cd /d "%~dp0"
setlocal

echo ==================== TS to MP4 one-click build ====================
echo.
echo Python version:
python --version
if errorlevel 1 (
    echo ERROR: python not found in PATH.
    pause
    exit /b 1
)
echo.

echo [1/4] Installing dependencies...
python -m pip install -r requirements.txt
echo.

echo [2/4] Installing/upgrading PyInstaller...
python -m pip install -U pyinstaller
if errorlevel 1 (
    echo.
    echo ERROR: PyInstaller install failed. Likely Python version too new.
    echo Try installing Python 3.12 or 3.13 and build with that instead.
    pause
    exit /b 1
)
echo.

echo [3/4] Building ts2mp4 (console + GUI)...
python -m PyInstaller ts2mp4.spec --noconfirm
if errorlevel 1 (
    echo.
    echo ERROR: PyInstaller build failed. See log above.
    pause
    exit /b 1
)
if not exist "dist\ts2mp4\ts2mp4.exe" (
    echo.
    echo ERROR: build finished but dist\ts2mp4\ts2mp4.exe not found.
    pause
    exit /b 1
)

echo.
echo [4/4] Bundling ffmpeg and creating launcher...
set "FF="
for %%I in (ffmpeg.exe) do set "FF=%%~$PATH:I"
if defined FF (
    if exist "%FF%" (
        copy "%FF%" "dist\ts2mp4\ffmpeg.exe" /y >nul
        echo Bundled ffmpeg.exe from PATH
        goto :launch
    )
)
rem PATH 中无 ffmpeg 时，使用项目根目录保留的 ffmpeg.exe 兜底
if exist "ffmpeg.exe" (
    copy "ffmpeg.exe" "dist\ts2mp4\ffmpeg.exe" /y >nul
    echo Bundled local ffmpeg.exe (project root)
    goto :launch
)
if exist "dist\ts2mp4\ffmpeg.exe" (
    echo ffmpeg.exe already present in dist, skip copy
    goto :launch
)
echo WARNING: ffmpeg.exe not found in PATH or project root.
echo          Please place ffmpeg.exe in project root or dist\ts2mp4\.

:launch


> "dist\ts2mp4\start_gui.bat" echo @echo off
>> "dist\ts2mp4\start_gui.bat" echo cd /d "%%~dp0"
>> "dist\ts2mp4\start_gui.bat" echo ts2mp4.exe --gui
>> "dist\ts2mp4\start_gui.bat" echo pause

echo.
echo ==================== Build complete ====================
echo Output folder: %CD%\dist\ts2mp4\
echo.
echo How to use:
echo   - Double-click dist\ts2mp4\start_gui.bat  --^> GUI
echo   - Double-click dist\ts2mp4\ts2mp4.exe     --^> console interactive mode
echo.
echo Target machine needs NO Python / PyCharm / PATH config (ffmpeg bundled).
echo Copy the whole dist\ts2mp4\ folder to any PC.
echo ==================================================
pause
