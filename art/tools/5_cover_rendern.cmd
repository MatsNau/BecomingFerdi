@echo off
rem Rendert die Cover-Zeichnung: art\cover\cover_2d.blend -> art\cover\cover_zeichnung.png (vorher in Blender speichern!)
cd /d "%~dp0\..\.."
"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b art\cover\cover_2d.blend -P art\tools\cover_rendern.py
pause
