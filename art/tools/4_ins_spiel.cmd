@echo off
rem Bringt die gefaerbten Ferdi-Bilder ins Spiel (Spritesheets nach public\ferdi) und rendert optional die Kulissen neu.
rem Aufruf:  4_ins_spiel.cmd            nur Ferdi-Sprites
rem          4_ins_spiel.cmd kulissen   zusaetzlich Haus und Diyaro neu rendern
setlocal
cd /d "%~dp0\..\.."
set B=C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe
"%B%" -b --factory-startup -P art\tools\sprites_export.py | findstr /i "sprite fehler error"
if /i "%1"=="kulissen" "%B%" -b --factory-startup -P art\tools\kulissen.py | findstr KULISSE
pause
