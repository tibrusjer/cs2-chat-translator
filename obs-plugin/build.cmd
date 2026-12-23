@echo off
rem Builds the plugin with MinGW gcc against the installed OBS. Only needed after changing plugin.c.
setlocal
if "%OBS%"=="" set "OBS=%ProgramFiles%\obs-studio"
gcc -shared -O2 -Wall -Wextra -s -static-libgcc -o "%~dp0cs2-chat-translator.dll" "%~dp0plugin.c" "%OBS%\bin\64bit\obs.dll" "%OBS%\bin\64bit\obs-frontend-api.dll"
