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

rem Locate Java 17: prefer JAVA_HOME, otherwise use Java from PATH.
if defined JAVA_HOME set "JAVA_HOME=%JAVA_HOME:"=%"
if defined JAVA_HOME (
  if exist "%JAVA_HOME%\bin\java.exe" (
    set "JAVA_EXE=%JAVA_HOME%\bin\java.exe"
  ) else (
    echo [ERREUR] JAVA_HOME ne pointe pas vers un JDK valide : "%JAVA_HOME%"
    goto :failure
  )
) else (
  where java.exe >nul 2>&1
  if errorlevel 1 (
    echo [ERREUR] JDK 17 introuvable. Installez Java 17 et definissez JAVA_HOME.
    goto :failure
  )
  set "JAVA_EXE=java.exe"
)

rem Call Java directly: FOR /F command substitution reparses quoted executable paths.
set "JAVA_VER="
set "JAVA_MAJOR="
set "JAVA_VERSION_LOG=%TEMP%\courtois-java-%RANDOM%-%RANDOM%.txt"
"%JAVA_EXE%" -version > "%JAVA_VERSION_LOG%" 2>&1
if errorlevel 1 (
  del "%JAVA_VERSION_LOG%" >nul 2>&1
  echo [ERREUR] Impossible de demarrer Java : "%JAVA_EXE%"
  goto :failure
)
for /f "usebackq tokens=1,2,3" %%A in ("%JAVA_VERSION_LOG%") do if /i "%%B"=="version" if not defined JAVA_VER set "JAVA_VER=%%~C"
del "%JAVA_VERSION_LOG%" >nul 2>&1
if not defined JAVA_VER (
  echo [ERREUR] Impossible de lire la version Java.
  goto :failure
)
for /f "tokens=1 delims=." %%V in ("%JAVA_VER%") do set "JAVA_MAJOR=%%V"
if not "%JAVA_MAJOR%"=="17" (
  echo [ERREUR] Ce projet utilise JDK 17. Version detectee : %JAVA_VER%
  echo          Adaptez JAVA_HOME pour pointer vers votre JDK 17.
  goto :failure
)
echo [OK] Java %JAVA_VER%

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
