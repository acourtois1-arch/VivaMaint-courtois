@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Courtois Terrain - Compilation APK Android
cd /d "%~dp0"
echo.
echo ============================================================
echo   COURTOIS TERRAIN - COMPILATION APK ANDROID
echo ============================================================
echo.

set "BUILD_TASK=assembleDebug"
set "BUILD_SOURCE=app\build\outputs\apk\debug\app-debug.apk"
set "BUILD_OUTPUT=Courtois-Terrain-debug.apk"
if /I "%~1"=="--aab" (
  set "BUILD_TASK=bundleRelease"
  set "BUILD_SOURCE=app\build\outputs\bundle\release\app-release.aab"
  set "BUILD_OUTPUT=Courtois-Terrain-non-signe.aab"
  goto :build
)
if /I "%~1"=="--release" goto :release
if /I "%~1"=="--signe" goto :release
if "%~1"=="" goto :build
echo [ERREUR] Option inconnue : "%~1"
goto :failure

:release
set "BUILD_TASK=assembleRelease"
set "BUILD_SOURCE=app\build\outputs\apk\release\app-release-unsigned.apk"
set "BUILD_OUTPUT=Courtois-Terrain-release-non-signe.apk"

:build
rem This script lives in the android folder beside settings.gradle.
if not exist "settings.gradle" (
  echo [ERREUR] Lancez COMPILER_APK.cmd depuis le dossier android du projet.
  goto :failure
)

call "%~dp0SIGNER_APK.cmd" --configurer-java
if errorlevel 1 goto :failure

rem Locate Android SDK, without overwriting an existing valid installation.
set "SDK_DIR="
if defined ANDROID_HOME if exist "%ANDROID_HOME%\platforms\android-36\android.jar" set "SDK_DIR=%ANDROID_HOME%"
if not defined SDK_DIR if defined ANDROID_SDK_ROOT if exist "%ANDROID_SDK_ROOT%\platforms\android-36\android.jar" set "SDK_DIR=%ANDROID_SDK_ROOT%"
if not defined SDK_DIR if defined LOCALAPPDATA if exist "%LOCALAPPDATA%\Android\Sdk\platforms\android-36\android.jar" set "SDK_DIR=%LOCALAPPDATA%\Android\Sdk"
if not defined SDK_DIR (
  echo [ERREUR] Android SDK Platform 36 introuvable.
  echo          Installez Android SDK Platform 36 avec Android Studio,
  echo          ou definissez ANDROID_HOME vers le repertoire du SDK.
  goto :failure
)
set "ANDROID_HOME=%SDK_DIR%"
set "ANDROID_SDK_ROOT=%SDK_DIR%"
echo [OK] Android SDK : "%SDK_DIR%"

rem Prefer the Gradle wrapper, if present. Otherwise Gradle 8.11.1 must be in PATH.
set "GRADLE_COMMAND="
if exist "gradlew.bat" (
  set "GRADLE_COMMAND=gradlew.bat"
) else (
  where gradle.bat >nul 2>&1
  if not errorlevel 1 set "GRADLE_COMMAND=gradle.bat"
  if not defined GRADLE_COMMAND (
    where gradle.exe >nul 2>&1
    if not errorlevel 1 set "GRADLE_COMMAND=gradle.exe"
  )
)
if not defined GRADLE_COMMAND (
  echo [ERREUR] Gradle introuvable.
  echo          Installez Gradle 8.11.1 dans PATH ou ajoutez le Gradle Wrapper
  echo          ^(gradlew.bat et dossier gradle/wrapper^) dans ce projet.
  goto :failure
)
echo [OK] Commande Gradle : %GRADLE_COMMAND%

echo.
echo Construction Gradle : %BUILD_TASK%
call "%GRADLE_COMMAND%" --no-daemon --stacktrace %BUILD_TASK%
if errorlevel 1 goto :failure

if not exist "%BUILD_SOURCE%" (
  echo [ERREUR] Fichier attendu introuvable : "%BUILD_SOURCE%"
  goto :failure
)
if not exist "APK" mkdir "APK"
if not exist "APK" goto :failure
copy /Y "%BUILD_SOURCE%" "APK\%BUILD_OUTPUT%" >nul
if errorlevel 1 goto :failure

echo [OK] Fichier : "%CD%\APK\%BUILD_OUTPUT%"
if /I "%~1"=="--signe" (
  call "%~dp0SIGNER_APK.cmd" "APK\%BUILD_OUTPUT%"
  if errorlevel 1 goto :failure
)
if not defined COURTOIS_NO_PAUSE pause
exit /b 0

:failure
echo.
echo Consultez le message d'erreur ci-dessus.
if not defined COURTOIS_NO_PAUSE pause
exit /b 1
