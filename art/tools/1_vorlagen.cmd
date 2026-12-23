@echo off
rem Schritt 1: Pausvorlagen aus art\mixamo\*.fbx rendern. Optional Namen: 1_vorlagen.cmd walk run
cd /d "%~dp0\..\.."
"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup -P art\tools\ferdi_vorlage.py -- %*
pause
