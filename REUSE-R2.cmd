@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
title Pokemon VH - reuse R2
echo ==== Pokemon VH - reuse R2 ====
if not exist "tools\reuse_r2.py" goto fail
echo Drag the clean v1.0.6 NDS into this window and press Enter.
set /p "OLD=ROM v1.0.6: "
set "OLD=%OLD:"=%"
if not exist "%OLD%" goto fail
echo Drag the R2 BPS patch into this window and press Enter.
set /p "PATCH=R2 BPS: "
set "PATCH=%PATCH:"=%"
if not exist "%PATCH%" goto fail
set "NEW=work\v108"
if exist "%NEW%\manifest.json" goto setup
echo Drag the previous extracted v108 folder into this window and press Enter.
set /p "NEW=v108 folder: "
set "NEW=%NEW:"=%"
if not exist "%NEW%\manifest.json" goto fail
:setup
if exist ".venv\Scripts\python.exe" goto deps
py -3 -m venv .venv
if not errorlevel 1 goto deps
python -m venv .venv
if errorlevel 1 goto fail
:deps
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -u tools\reuse_r2.py "%OLD%" "%PATCH%" --new "%NEW%"
if errorlevel 1 goto fail
echo.
echo Output: "%CD%\work\r2-review"
echo Send report.json, story-review.jsonl and system-review.jsonl privately.
pause
exit /b 0
:fail
echo Stopped. Take a screenshot of the error above.
pause
exit /b 1
