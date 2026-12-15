@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "COURTOIS_KEY_DIR=%LOCALAPPDATA%\CourtoisTerrain\signature"
set "COURTOIS_KEY=%COURTOIS_KEY_DIR%\courtois-terrain.p12"

if /I "%~1"=="--creer-cle" (
  if exist "%COURTOIS_KEY%" (
    echo Cle Courtois deja presente : "%COURTOIS_KEY%"
    exit /b 0
  )
  if not exist "%COURTOIS_KEY_DIR%" mkdir "%COURTOIS_KEY_DIR%"
  if not exist "%COURTOIS_KEY_DIR%" exit /b 1
  set "KEYTOOL=keytool.exe"
  if defined JAVA_HOME if exist "%JAVA_HOME%\bin\keytool.exe" set "KEYTOOL=%JAVA_HOME%\bin\keytool.exe"
  echo Choisissez le mot de passe de la cle de signature et conservez-le.
  call :create_key
  exit /b
)

if "%~1"=="" (
  echo Utilisation : SIGNER_APK.cmd --creer-cle
  echo               SIGNER_APK.cmd chemin\vers\app-release-unsigned.apk
  exit /b 1
)
if not exist "%~f1" (
  echo APK source introuvable : "%~f1"
  exit /b 1
)
if not exist "%COURTOIS_KEY%" (
  echo Cle Courtois introuvable : "%COURTOIS_KEY%"
  echo Pour une premiere installation, lancez SIGNER_APK.cmd --creer-cle.
  echo Pour une mise a jour, restaurez d'abord la cle utilisee la premiere fois.
  exit /b 1
)

set "SDK=%ANDROID_HOME%"
if not defined SDK set "SDK=%ANDROID_SDK_ROOT%"
if not defined SDK set "SDK=%LOCALAPPDATA%\Android\Sdk"
set "SIGNER=%SDK%\build-tools\35.0.0\apksigner.bat"
if not exist "%SIGNER%" (
  echo Android SDK Build-Tools 35.0.0 introuvable : "%SIGNER%"
  exit /b 1
)

set "SIGNED_APK=%~dpn1-signe.apk"
call "%SIGNER%" sign --ks "%COURTOIS_KEY%" --ks-key-alias courtois-terrain --out "%SIGNED_APK%" "%~f1"
if errorlevel 1 exit /b 1
call "%SIGNER%" verify --verbose "%SIGNED_APK%"
if errorlevel 1 exit /b 1
echo APK a installer : "%SIGNED_APK%"
exit /b 0

:create_key
"%KEYTOOL%" -genkeypair -storetype PKCS12 -keystore "%COURTOIS_KEY%" -alias courtois-terrain -keyalg RSA -keysize 3072 -validity 12500 -dname "CN=Courtois Terrain, O=Entreprise Courtois, C=FR"
if errorlevel 1 exit /b 1
echo Sauvegardez cette cle et son mot de passe separement : "%COURTOIS_KEY%"
exit /b 0
