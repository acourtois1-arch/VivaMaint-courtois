@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "COURTOIS_KEY_DIR=%LOCALAPPDATA%\CourtoisTerrain\signature"
set "COURTOIS_KEY=%COURTOIS_KEY_DIR%\courtois-terrain.p12"

if /I "%~1"=="--configurer-java" goto :configureJava
if /I "%~1"=="--creer-cle" goto :createKey
if /I "%~1"=="--creer-cle-play" goto :createPlayKey

set "APK_SOURCE=%~f1"
if "%~1"=="" set "APK_SOURCE=%~dp0APK\Courtois-Terrain-release-non-signe.apk"
if not exist "%APK_SOURCE%" (
  echo APK source introuvable : "%APK_SOURCE%"
  echo Utilisation : SIGNER_APK.cmd [chemin\vers\app-release-unsigned.apk]
  exit /b 1
)
if /I not "%APK_SOURCE:~-4%"==".apk" (
  echo [ERREUR] Le fichier source doit etre un APK.
  exit /b 1
)
if not exist "%COURTOIS_KEY%" (
  echo Cle Courtois introuvable : "%COURTOIS_KEY%"
  echo Pour une premiere installation, lancez SIGNER_APK.cmd --creer-cle.
  echo Pour une mise a jour, restaurez d'abord la cle utilisee la premiere fois.
  exit /b 1
)

call :selectJdk
if errorlevel 1 exit /b 1
call :findApkSigner
if errorlevel 1 exit /b 1

for %%F in ("%APK_SOURCE%") do set "APK_STEM=%%~nF"
for %%F in ("%APK_SOURCE%") do set "APK_DIR=%%~dpF"
if /I "%APK_STEM:~-10%"=="-non-signe" set "APK_STEM=%APK_STEM:~0,-10%"
set "SIGNED_APK=%APK_DIR%%APK_STEM%-signe.apk"
set "TEMP_APK=%SIGNED_APK%.%RANDOM%-%RANDOM%.tmp"
"%JAVA_HOME%\bin\java.exe" -jar "%COURTOIS_APKSIGNER%" sign --v4-signing-enabled false --ks "%COURTOIS_KEY%" --ks-key-alias courtois-terrain --out "%TEMP_APK%" "%APK_SOURCE%"
if errorlevel 1 goto :signFailure
"%JAVA_HOME%\bin\java.exe" -jar "%COURTOIS_APKSIGNER%" verify --verbose "%TEMP_APK%"
if errorlevel 1 goto :signFailure
move /Y "%TEMP_APK%" "%SIGNED_APK%" >nul
if errorlevel 1 goto :signFailure
echo APK a installer : "%SIGNED_APK%"
exit /b 0

:signFailure
if exist "%TEMP_APK%" del "%TEMP_APK%"
exit /b 1

:configureJava
call :selectJdk
if errorlevel 1 exit /b 1
endlocal & set "JAVA_HOME=%COURTOIS_SELECTED_JDK%" & exit /b 0

:createPlayKey
set "COURTOIS_KEY=%COURTOIS_KEY_DIR%\courtois-terrain-upload.p12"
set "COURTOIS_KEY_ALIAS=courtois-terrain-upload"
set "COURTOIS_KEY_NAME=Courtois Terrain Play Upload"
goto :generateKey

:createKey
set "COURTOIS_KEY_ALIAS=courtois-terrain"
set "COURTOIS_KEY_NAME=Courtois Terrain"

:generateKey
if exist "%COURTOIS_KEY%" (
  echo Cle Courtois deja presente : "%COURTOIS_KEY%"
  exit /b 0
)
call :selectJdk
if errorlevel 1 exit /b 1
if not exist "%COURTOIS_KEY_DIR%" mkdir "%COURTOIS_KEY_DIR%"
if not exist "%COURTOIS_KEY_DIR%" exit /b 1
echo Choisissez le mot de passe de la cle de signature et conservez-le.
"%JAVA_HOME%\bin\keytool.exe" -genkeypair -storetype PKCS12 -keystore "%COURTOIS_KEY%" -alias "%COURTOIS_KEY_ALIAS%" -keyalg RSA -keysize 3072 -validity 12500 -dname "CN=%COURTOIS_KEY_NAME%, O=Entreprise Courtois, C=FR"
if errorlevel 1 exit /b 1
echo Sauvegardez cette cle et son mot de passe separement : "%COURTOIS_KEY%"
exit /b 0

:selectJdk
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
  exit /b 1
)
set "JAVA_HOME=%COURTOIS_SELECTED_JDK%"
echo [OK] Java %COURTOIS_JAVA_VERSION%
echo [OK] JDK : "%JAVA_HOME%"
set "PATH=%JAVA_HOME%\bin;%PATH%"
exit /b 0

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
if not exist "%~1\bin\keytool.exe" exit /b 0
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

:findApkSigner
set "COURTOIS_APKSIGNER="
if defined ANDROID_HOME call :findSdkApkSigner "%ANDROID_HOME:"=%"
if not defined COURTOIS_APKSIGNER if defined ANDROID_SDK_ROOT call :findSdkApkSigner "%ANDROID_SDK_ROOT:"=%"
if not defined COURTOIS_APKSIGNER call :findSdkApkSigner "%LOCALAPPDATA%\Android\Sdk"
if defined COURTOIS_APKSIGNER exit /b 0

set "COURTOIS_APKSIGNER=%LOCALAPPDATA%\CourtoisTerrain\outils\build-tools-35.0.0\apksigner.jar"
if not exist "%~dp0InstallerApkSigner.java" (
  echo [ERREUR] InstallerApkSigner.java est introuvable. Decompressez le kit complet.
  exit /b 1
)
"%JAVA_HOME%\bin\java.exe" "%~dp0InstallerApkSigner.java" "%COURTOIS_APKSIGNER%"
exit /b

:findSdkApkSigner
if exist "%~1\build-tools\35.0.0\lib\apksigner.jar" (
  set "COURTOIS_APKSIGNER=%~1\build-tools\35.0.0\lib\apksigner.jar"
  exit /b 0
)
for /d %%D in ("%~1\build-tools\*") do (
  if exist "%%~fD\lib\apksigner.jar" set "COURTOIS_APKSIGNER=%%~fD\lib\apksigner.jar"
)
exit /b 0
