@echo off
rem Builds obs-plugin\cs2-chat-translator.dll from plugin.c and the .def import lists (MinGW gcc or MSVC cl).
setlocal
set "HERE=%~dp0"
set "WORK=%HERE%..\build\obs-plugin"
if not exist "%WORK%" mkdir "%WORK%"
where gcc >nul 2>nul
if %ERRORLEVEL%==0 (
  dlltool -d "%HERE%obs.def" -l "%WORK%\libobs.a" || exit /b 1
  dlltool -d "%HERE%obs-frontend-api.def" -l "%WORK%\libobs-frontend-api.a" || exit /b 1
  gcc -shared -O2 -Wall -Wextra -s -static-libgcc -Wl,--no-insert-timestamp -o "%HERE%cs2-chat-translator.dll" "%HERE%plugin.c" "%WORK%\libobs.a" "%WORK%\libobs-frontend-api.a" || exit /b 1
  exit /b 0
)
where cl >nul 2>nul
if %ERRORLEVEL%==0 (
  lib /nologo /machine:x64 /def:"%HERE%obs.def" /out:"%WORK%\obs.lib" || exit /b 1
  lib /nologo /machine:x64 /def:"%HERE%obs-frontend-api.def" /out:"%WORK%\obs-frontend-api.lib" || exit /b 1
  cl /nologo /O2 /W4 /LD /MD "%HERE%plugin.c" /Fe:"%HERE%cs2-chat-translator.dll" /Fo:"%WORK%\plugin.obj" /link /Brepro /implib:"%WORK%\plugin.lib" "%WORK%\obs.lib" "%WORK%\obs-frontend-api.lib" user32.lib || exit /b 1
  exit /b 0
)
echo Neither MinGW gcc nor MSVC cl was found on PATH. 1>&2
exit /b 1
