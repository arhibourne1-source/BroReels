@echo off
setlocal EnableExtensions DisableDelayedExpansion
title BroReels
chcp 65001 >nul
cd /d "%~dp0" || goto :failed
set "PYTHONPATH="
set "PYTHONHOME="
set "PYTHONUTF8=1"
set "EXE="
for %%V in (313 314 312 311 310) do if not defined EXE if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "EXE=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
if defined EXE goto :run
where py.exe >nul 2>nul
if not errorlevel 1 goto :usepy
where python.exe >nul 2>nul
if errorlevel 1 goto :failed
set "EXE=python.exe"
:run
"%EXE%" -B -s -X utf8 "%~dp0studio.py"
if errorlevel 1 goto :failed
exit /b 0
:usepy
py -3 -B -s -X utf8 "%~dp0studio.py"
if errorlevel 1 goto :failed
exit /b 0
:failed
echo.
echo Проверьте, что архив полностью распакован и установлен Python 3.10 или новее с Tcl/Tk.
pause
exit /b 1
