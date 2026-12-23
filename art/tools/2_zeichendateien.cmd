@echo off
rem Schritt 2: Zeichendateien art\ferdi\<name>_2d.blend anlegen (bestehende werden NICHT ueberschrieben)
cd /d "%~dp0\..\.."
"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup -P art\tools\setup_ferdi2d.py -- %*
pause
