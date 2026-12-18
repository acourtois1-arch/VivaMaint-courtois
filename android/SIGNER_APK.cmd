@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "COURTOIS_KEY_DIR=%LOCALAPPDATA%\CourtoisTerrain\signature"
set "COURTOIS_KEY=%COURTOIS_KEY_DIR%\courtois-terrain.p12"

if /I "%~1"=="--configurer-java" goto :configureJava
if /I "%~1"=="--creer-cle" goto :createKey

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

call :selectJdk
if errorlevel 1 exit /b 1

set "SIGNED_APK=%~dpn1-signe.apk"
call "%SIGNER%" sign --ks "%COURTOIS_KEY%" --ks-key-alias courtois-terrain --out "%SIGNED_APK%" "%~f1"
if errorlevel 1 exit /b 1
call "%SIGNER%" verify --verbose "%SIGNED_APK%"
if errorlevel 1 exit /b 1
echo APK a installer : "%SIGNED_APK%"
exit /b 0

:configureJava
call :selectJdk
if errorlevel 1 exit /b 1
endlocal & set "JAVA_HOME=%COURTOIS_SELECTED_JDK%" & exit /b 0

:createKey
if exist "%COURTOIS_KEY%" (
  echo Cle Courtois deja presente : "%COURTOIS_KEY%"
  exit /b 0
)
call :selectJdk
if errorlevel 1 exit /b 1
if not exist "%COURTOIS_KEY_DIR%" mkdir "%COURTOIS_KEY_DIR%"
if not exist "%COURTOIS_KEY_DIR%" exit /b 1
echo Choisissez le mot de passe de la cle de signature et conservez-le.
"%JAVA_HOME%\bin\keytool.exe" -genkeypair -storetype PKCS12 -keystore "%COURTOIS_KEY%" -alias courtois-terrain -keyalg RSA -keysize 3072 -validity 12500 -dname "CN=Courtois Terrain, O=Entreprise Courtois, C=FR"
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
