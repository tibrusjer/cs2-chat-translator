@echo off
rem Makes dist\CS2-Chat-Translator-Setup-<version>.exe and dist\CS2-Chat-Translator-Portable-<version>.zip. Needs Inno Setup 6.5 or newer. See RELEASING.md.
rem Optional argument: "libs" stops after compiling the OBS plugin and ctranslate2; "app" stops after building dist\CS2 Chat Translator\; "pack" packs an already-built dist\CS2 Chat Translator\.
setlocal
cd /d "%~dp0.."
set "STEP=%~1"
set "PY=build\venv\Scripts\python.exe"
if /i "%STEP%"=="pack" goto pack

call obs-plugin\build.cmd || exit /b 1
if exist "%PY%" goto check_deps
rem Not in a ( ) block: cmd would fill in SYS_PY before it is set.
set "SYS_PY=py -3.14"
%SYS_PY% -V >nul 2>nul || set "SYS_PY=python"
%SYS_PY% -c "import sys; raise SystemExit(0 if sys.version_info[:2]==(3,14) else 1)" || exit /b 1
%SYS_PY% -m venv build\venv || exit /b 1
"%PY%" -m pip install -r requirements.txt pyinstaller==6.22.3 || exit /b 1
goto ready

:check_deps
"%PY%" -c "import PySide6" >nul 2>nul || "%PY%" -m pip install -r requirements.txt || exit /b 1

:ready
"%PY%" installer\build_ctranslate2.py || exit /b 1
if /i "%STEP%"=="libs" exit /b 0
for /f %%v in ('%PY% installer\prepare.py') do set "VERSION=%%v"
if "%VERSION%"=="" exit /b 1
"%PY%" -m PyInstaller --clean --noconfirm --log-level WARN --workpath build\work --distpath dist installer\app.spec || exit /b 1
"%PY%" installer\check_icon.py || exit /b 1
if /i "%STEP%"=="app" exit /b 0

:pack
if "%VERSION%"=="" (
  for /f %%v in ('%PY% -c "import cs2trans; print(cs2trans.__version__)"') do set "VERSION=%%v"
)
if "%VERSION%"=="" exit /b 1
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
"%ISCC%" /Qp /DVersion=%VERSION% installer\setup.iss || exit /b 1
echo Done: dist\CS2-Chat-Translator-Setup-%VERSION%.exe
"%PY%" installer\portable.py %VERSION% || exit /b 1
