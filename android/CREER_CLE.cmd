@echo off
setlocal EnableExtensions DisableDelayedExpansion
if "%~1"=="" goto :apk
if /I "%~1"=="--play" goto :play
echo Utilisation : CREER_CLE.cmd [--play]
exit /b 1

:apk
call "%~dp0SIGNER_APK.cmd" --creer-cle
goto :finish

:play
call "%~dp0SIGNER_APK.cmd" --creer-cle-play

:finish
set "RESULT=%errorlevel%"
if not defined COURTOIS_NO_PAUSE pause
exit /b %RESULT%
