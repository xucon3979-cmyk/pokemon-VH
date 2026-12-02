@echo off
setlocal DisableDelayedExpansion
title Pokemon VH - ROM text extractor
cd /d "%~dp0"
echo ========================================
echo Pokemon VH - Windows text extractor
echo ========================================
echo Project folder: "%CD%"
if not exist "tools\extract.py" goto missing
if not exist "requirements.txt" goto missing
set "ROM=%~1"
if defined ROM goto checkrom
echo Drag your NDS file INTO this window and press Enter.
set /p "ROM=ROM path: "
:checkrom
set "ROM=%ROM:"=%"
if not defined ROM goto fail
if not exist "%ROM%" goto badrom
if /i not "%ROM:~-4%"==".nds" goto badrom
if exist ".venv\Scripts\python.exe" goto install
echo Checking Python...
py -3 --version
if errorlevel 1 goto fallback
py -3 -m venv .venv
if errorlevel 1 goto fail
goto install
:fallback
python --version
if errorlevel 1 goto nopython
python -m venv .venv
if errorlevel 1 goto fail
:install
echo Installing dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Running codec tests...
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto fail
if exist "work\v108" goto existing
echo Reading ROM: "%ROM%"
".venv\Scripts\python.exe" -u tools\extract.py "%ROM%" --out work\v108
set "EXTRACT_EXIT=%ERRORLEVEL%"
if not exist "work\v108\manifest.json" goto fail
echo Creating ZIP...
".venv\Scripts\python.exe" -c "import shutil; shutil.make_archive('work/v108-text','zip','work/v108')"
if errorlevel 1 goto fail
echo Output: "%CD%\work\v108-text.zip"
echo Extract exit code: %EXTRACT_EXIT%
echo Share the ZIP privately, not on GitHub.
pause
exit /b %EXTRACT_EXIT%
:missing
echo Missing project files. Extract the whole GitHub ZIP first.
goto fail
:badrom
echo ROM not found or invalid extension.
goto fail
:nopython
echo Python 3 is missing. Install it from python.org and enable Add Python to PATH.
goto fail
:existing
echo work\v108 already exists. Rename it before extracting again.
goto fail
:fail
echo Extraction stopped. Take a screenshot of the error above.
pause
exit /b 1
