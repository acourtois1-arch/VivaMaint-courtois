@echo off
call "%~dp0COMPILER_APK.cmd" --aab
exit /b %errorlevel%
