@echo off
rem Faerbt die gezeichneten Ferdi-Linien automatisch (arbeitet auf einer Kopie, Blender darf offen sein).
rem Ergebnis: art\ferdi\render\<name>\k_####.png und art\ferdi\render\<name>_bogen.png
rem Aufruf ohne Argument = alle, sonst z. B.  3_faerben.cmd run idle
setlocal
cd /d "%~dp0\..\.."
set B=C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe
set NAMEN=%*
if "%NAMEN%"=="" set NAMEN=walk run idle jump fall
for %%N in (%NAMEN%) do (
  if exist "art\ferdi\%%N_2d.blend" (
    if not exist "art\vorlage\%%N\teile" "%B%" -b --factory-startup -P art\tools\ferdi_vorlage.py -- %%N --labels
    copy /y "art\ferdi\%%N_2d.blend" "%TEMP%\ferdi_%%N_kopie.blend" >nul
    "%B%" -b "%TEMP%\ferdi_%%N_kopie.blend" --factory-startup -P art\tools\faerben_auto.py -- %%N art\ferdi\render | findstr FAERBEN
    del "%TEMP%\ferdi_%%N_kopie.blend"
  )
)
pause
