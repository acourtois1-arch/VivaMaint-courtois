@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Courtois Terrain - Compilation APK Android
cd /d "%~dp0"
echo.
echo ============================================================
echo   COURTOIS TERRAIN - COMPILATION APK ANDROID
echo ============================================================
echo.

rem This script lives in the android folder beside settings.gradle.
if not exist "settings.gradle" (
  echo [ERREUR] Lancez COMPILER_APK.cmd depuis le dossier android du projet.
  goto :failure
)

rem Keep Java selection local to this compilation.
set "COURTOIS_SELECTED_JDK="
set "COURTOIS_JAVA_VERSION="
set "COURTOIS_JAVA_LOG=%TEMP%\courtois-java-%RANDOM%-%RANDOM%.txt"

if defined COURTOIS_JDK_HOME call :tryJdk "%COURTOIS_JDK_HOME:"=%"
if not defined COURTOIS_SELECTED_JDK if defined JAVA_HOME call :tryJdk "%JAVA_HOME:"=%"
if not defined COURTOIS_SELECTED_JDK (
  for /f "delims=" %%J in ('where.exe $PATH:java.exe 2^>nul') do (
    if not defined COURTOIS_SELECTED_JDK for %%D in ("%%~dpJ..") do call :tryJdk "%%~fD"
  )
)
if not defined COURTOIS_SELECTED_JDK (
  for %%R in ("%ProgramFiles%" "%ProgramW6432%" "%LOCALAPPDATA%\Programs") do (
    if not defined COURTOIS_SELECTED_JDK if not "%%~R"=="" call :findInstalledJdk "%%~R"
  )
)
if not defined COURTOIS_SELECTED_JDK (
  echo [ERREUR] Aucun JDK compatible trouve ^(Java 17 a 23^).
  echo          Installez un JDK 17 ou indiquez son dossier avec COURTOIS_JDK_HOME.
  goto :failure
)
set "JAVA_HOME=%COURTOIS_SELECTED_JDK%"
echo [OK] Java %COURTOIS_JAVA_VERSION%
echo [OK] JDK : "%JAVA_HOME%"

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
echo [1/2] Compilation de l'APK installable...
call "%GRADLE_COMMAND%" --no-daemon --stacktrace assembleRelease
if errorlevel 1 (
  echo [ERREUR] Echec de la compilation Gradle.
  goto :failure
)

set "APK_SOURCE=%CD%\app\build\outputs\apk\release\app-release-unsigned.apk"
if not exist "%APK_SOURCE%" (
  echo [ERREUR] Gradle a termine, mais aucun APK trouve :
  echo          "%APK_SOURCE%"
  goto :failure
)

echo [2/2] Signature avec la cle Courtois...
if not exist "APK" mkdir "APK"
if errorlevel 1 goto :failure
copy /Y "%APK_SOURCE%" "APK\Courtois-Terrain.apk" >nul
if errorlevel 1 goto :failure
call SIGNER_APK.cmd "APK\Courtois-Terrain.apk"
if errorlevel 1 goto :failure
del "APK\Courtois-Terrain.apk"

echo.
echo ============================================================
echo   COMPILATION REUSSIE
echo ============================================================
echo APK : "%CD%\APK\Courtois-Terrain-signe.apk"
echo.
pause
exit /b 0

:failure
echo.
echo Consultez le message d'erreur ci-dessus.
echo.
pause
exit /b 1

:findInstalledJdk
call :tryJdk "%~1\Android\Android Studio\jbr"
if defined COURTOIS_SELECTED_JDK exit /b 0
for %%V in ("Eclipse Adoptium" "Microsoft" "Java" "Amazon Corretto" "BellSoft" "Zulu" "OpenJDK") do (
  for /d %%D in ("%~1\%%~V\*") do if not defined COURTOIS_SELECTED_JDK call :tryJdk "%%~fD"
)
exit /b 0

:tryJdk
if not exist "%~1\bin\java.exe" exit /b 0
if not exist "%~1\bin\javac.exe" exit /b 0
set "COURTOIS_CANDIDATE_VERSION="
set "COURTOIS_CANDIDATE_MAJOR="
"%~1\bin\java.exe" -version > "%COURTOIS_JAVA_LOG%" 2>&1
if errorlevel 1 (
  del "%COURTOIS_JAVA_LOG%" >nul 2>&1
  exit /b 0
)
for /f "usebackq tokens=1,2,3" %%A in ("%COURTOIS_JAVA_LOG%") do if /i "%%B"=="version" if not defined COURTOIS_CANDIDATE_VERSION set "COURTOIS_CANDIDATE_VERSION=%%~C"
del "%COURTOIS_JAVA_LOG%" >nul 2>&1
if not defined COURTOIS_CANDIDATE_VERSION exit /b 0
for /f "tokens=1 delims=.-+" %%V in ("%COURTOIS_CANDIDATE_VERSION%") do set "COURTOIS_CANDIDATE_MAJOR=%%V"
if not defined COURTOIS_CANDIDATE_MAJOR exit /b 0
if %COURTOIS_CANDIDATE_MAJOR% LSS 17 exit /b 0
if %COURTOIS_CANDIDATE_MAJOR% GTR 23 exit /b 0
set "COURTOIS_SELECTED_JDK=%~1"
set "COURTOIS_JAVA_VERSION=%COURTOIS_CANDIDATE_VERSION%"
exit /b 0
