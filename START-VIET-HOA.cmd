@echo off
setlocal
cd /d "%~dp0"
set "ROM=%~1"
if not defined ROM (
    echo Drag the original v1.0.8 NDS file onto this CMD file.
    set /p "ROM=Or enter full ROM path: "
)
set "ROM=%ROM:"=%"
if not exist "%ROM%" (
    echo ROM not found.
    goto fail
)
where py >nul 2>&1 || (
    echo Python launcher missing. Install Python 3 from python.org first.
    goto fail
)
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" -m unittest discover -s tests -v || goto fail
if exist "work\v108" (
    echo work\v108 already exists. Rename that folder first to preserve your work.
    goto fail
)
".venv\Scripts\python.exe" tools\extract.py "%ROM%" --out work\v108
set "EXTRACT_EXIT=%ERRORLEVEL%"
if not exist "work\v108\manifest.json" goto fail
".venv\Scripts\python.exe" -c "import shutil; shutil.make_archive('work/v108-text','zip','work/v108')" || goto fail
echo.
echo Output: work\v108-text.zip
echo Share the ZIP privately, not on the public GitHub repository.
echo Extract exit code: %EXTRACT_EXIT% (0 means no parser errors reported).
pause
exit /b %EXTRACT_EXIT%
:fail
echo Stopped. See the error above.
pause
exit /b 1
