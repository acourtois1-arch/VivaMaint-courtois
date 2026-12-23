@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not "%~2"=="" if /I not "%~2"=="--cle-application" (
  echo [ERREUR] Option inconnue : "%~2"
  exit /b 1
)
if not "%~3"=="" exit /b 1
set "KEY_DIR=%LOCALAPPDATA%\CourtoisTerrain\signature"
set "KEY_ALIAS=courtois-terrain-upload"
if /I "%~2"=="--cle-application" set "KEY_ALIAS=courtois-terrain"
set "KEY=%KEY_DIR%\%KEY_ALIAS%.p12"

set "BUNDLE=%~f1"
if "%~1"=="" set "BUNDLE=%~dp0APK\Courtois-Terrain-non-signe.aab"
if not exist "%BUNDLE%" (
  echo Bundle source introuvable : "%BUNDLE%"
  echo Utilisation : SIGNER_AAB.cmd [chemin\vers\app-release.aab] [--cle-application]
  exit /b 1
)
if /I not "%BUNDLE:~-4%"==".aab" (
  echo [ERREUR] Le fichier source doit etre un AAB.
  exit /b 1
)
if not exist "%KEY%" (
  echo Cle introuvable : "%KEY%"
  echo Pour une premiere publication, lancez CREER_CLE.cmd --play.
  echo Pour une mise a jour, restaurez la cle d'importation enregistree dans Play Console.
  exit /b 1
)
call "%~dp0SIGNER_APK.cmd" --configurer-java
if errorlevel 1 exit /b 1
if not exist "%JAVA_HOME%\bin\jarsigner.exe" (
  echo [ERREUR] jarsigner est introuvable. Utilisez un JDK complet.
  exit /b 1
)

for %%F in ("%BUNDLE%") do set "STEM=%%~nF"
for %%F in ("%BUNDLE%") do set "BUNDLE_DIR=%%~dpF"
if /I "%STEM:~-10%"=="-non-signe" set "STEM=%STEM:~0,-10%"
set "SIGNED=%BUNDLE_DIR%%STEM%-signe.aab"
set "TEMP_BUNDLE=%SIGNED%.%RANDOM%-%RANDOM%.tmp"
set "VERIFY_LOG=%TEMP_BUNDLE%.log"

"%JAVA_HOME%\bin\jarsigner.exe" -keystore "%KEY%" -storetype PKCS12 -signedjar "%TEMP_BUNDLE%" "%BUNDLE%" "%KEY_ALIAS%"
if errorlevel 1 goto :failure
"%JAVA_HOME%\bin\jarsigner.exe" -J-Duser.language=en -J-Duser.country=US -verify "%TEMP_BUNDLE%" > "%VERIFY_LOG%" 2>&1
if errorlevel 1 goto :failure
findstr /x /l /c:"jar verified." "%VERIFY_LOG%" >nul
if errorlevel 1 goto :failure
del "%VERIFY_LOG%"
move /Y "%TEMP_BUNDLE%" "%SIGNED%" >nul
if errorlevel 1 goto :failure
echo [OK] AAB a importer dans Play Console : "%SIGNED%"
exit /b 0

:failure
if exist "%VERIFY_LOG%" type "%VERIFY_LOG%"
if exist "%VERIFY_LOG%" del "%VERIFY_LOG%"
if exist "%TEMP_BUNDLE%" del "%TEMP_BUNDLE%"
echo [ERREUR] Impossible de produire un AAB signe et verifie.
exit /b 1
