@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PY=py -3
where py >nul 2>nul
if errorlevel 1 set PY=python
%PY% -B -X utf8 probe.py diagnose --example
if errorlevel 1 goto fail
%PY% -B -X utf8 probe.py check templates/report.json
if errorlevel 1 goto fail
%PY% -B -X utf8 probe.py grade templates/boundary.json templates/answers.json
if errorlevel 1 goto fail
echo OFFLINE DEMO OK
pause
exit /b 0
:fail
echo Check Python 3.11+ or open index.html.
pause
exit /b 1
