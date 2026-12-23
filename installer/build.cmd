@echo off
rem Makes dist\CS2-Chat-Translator-Setup-<version>.exe and dist\CS2-Chat-Translator-Portable-<version>.zip. Needs Inno Setup 6.5 or newer. See RELEASING.md.
setlocal
cd /d "%~dp0.."
set "PY=build\venv\Scripts\python.exe"
if not exist "%PY%" (
  py -3.14 -m venv build\venv || exit /b 1
  "%PY%" -m pip install -r requirements.txt pyinstaller==6.22.3 || exit /b 1
)
for /f %%v in ('%PY% installer\prepare.py') do set "VERSION=%%v"
if "%VERSION%"=="" exit /b 1
"%PY%" -m PyInstaller --clean --noconfirm --log-level WARN --workpath build\work --distpath dist installer\app.spec || exit /b 1
"%PY%" installer\check_icon.py || exit /b 1
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
"%ISCC%" /Qp /DVersion=%VERSION% installer\setup.iss || exit /b 1
echo Done: dist\CS2-Chat-Translator-Setup-%VERSION%.exe
"%PY%" installer\portable.py %VERSION% || exit /b 1
