@echo off
call "%~dp0COMPILER_APK.cmd" --release
exit /b %errorlevel%
