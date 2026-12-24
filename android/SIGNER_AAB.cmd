@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Courtois Terrain - Signature AAB
set "RESULT=1"
echo.
echo === Courtois Terrain - Signature AAB ===
echo.

if not "%~2"=="" if /I not "%~2"=="--cle-application" goto :usage
if not "%~3"=="" goto :usage
set "KEY_DIR=%LOCALAPPDATA%\CourtoisTerrain\signature"
set "KEY_ALIAS=courtois-terrain-upload"
if /I "%~2"=="--cle-application" set "KEY_ALIAS=courtois-terrain"
set "KEY=%KEY_DIR%\%KEY_ALIAS%.p12"

set "BUNDLE=%~f1"
if "%~1"=="" set "BUNDLE=%~dp0APK\Courtois-Terrain-non-signe.aab"
if not exist "%BUNDLE%" (
  echo [ERREUR] AAB non signe introuvable : "%BUNDLE%"
  echo Lancez COMPILER_AAB.cmd ou glissez votre fichier .aab non signe sur ce script.
  goto :finish
)
if /I not "%BUNDLE:~-4%"==".aab" (
  echo [ERREUR] Le fichier source doit etre un AAB.
  goto :finish
)
if not exist "%KEY%" (
  echo [ERREUR] Cle introuvable : "%KEY%"
  if /I "%KEY_ALIAS%"=="courtois-terrain-upload" (
    echo Pour une premiere publication, lancez CREER_CLE.cmd --play.
    echo Si une cle d'importation est deja enregistree dans Play Console, utilisez celle-ci.
  ) else (
    echo Retrouvez la cle APK Courtois Terrain utilisee precedemment.
  )
  goto :finish
)
call "%~dp0SIGNER_APK.cmd" --configurer-java
if errorlevel 1 goto :finish
if not exist "%JAVA_HOME%\bin\jarsigner.exe" (
  echo [ERREUR] jarsigner est introuvable. Utilisez un JDK complet.
  goto :finish
)

for %%F in ("%BUNDLE%") do set "STEM=%%~nF"
for %%F in ("%BUNDLE%") do set "BUNDLE_DIR=%%~dpF"
if /I "%STEM:~-10%"=="-non-signe" set "STEM=%STEM:~0,-10%"
set "SIGNED=%BUNDLE_DIR%%STEM%-signe.aab"
set "TEMP_BUNDLE=%SIGNED%.%RANDOM%-%RANDOM%.tmp"
set "VERIFY_LOG=%TEMP_BUNDLE%.log"

echo AAB source : "%BUNDLE%"
echo Cle utilisee : "%KEY%"
echo Saisissez le mot de passe de cette cle lorsque Java le demande.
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
set "RESULT=0"
goto :finish

:failure
if exist "%VERIFY_LOG%" type "%VERIFY_LOG%"
if exist "%VERIFY_LOG%" del "%VERIFY_LOG%"
if exist "%TEMP_BUNDLE%" del "%TEMP_BUNDLE%"
echo [ERREUR] Impossible de produire un AAB signe et verifie.
goto :finish

:usage
echo [ERREUR] Arguments invalides.
echo Utilisation : SIGNER_AAB.cmd [chemin\vers\app-release.aab] [--cle-application]

:finish
echo.
if not defined COURTOIS_NO_PAUSE pause
exit /b %RESULT%
