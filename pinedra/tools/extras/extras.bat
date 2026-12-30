@echo off
rem extras.bat: put this folder beside ArkRetro's OutRun2DC.bat and drop the image of your PS2 disc (SLES-53998) on this file.
rem What the converted disc lacks (EXTRAS.DAT, UVPLACES.DAT, CAMPCARS.DAT) and the languages (LANG_EN.DAT and the others) come
rem out in the folder "out" here, in about ten minutes. Or: extras.bat PS2.iso en fr   (those languages only)
setlocal
title OutRun 2006 Coast 2 Coast: what the converted disc lacks
set "P=%~dp0..\programa"
set "I=%~1"
if not exist "%P%\python\python.exe" echo This folder goes beside OutRun2DC.bat, where "programa" is.& goto end
if not exist "%~1" echo Drop the image of your PS2 disc on this file.& goto end
if not exist "%~dp0out" mkdir "%~dp0out"
shift /1
"%P%\python\python.exe" "%~dp0ps2_extras.py" "%I%" "%~dp0out" && "%P%\python\python.exe" "%~dp0languages.py" "%P%" "%I%" "%~dp0out" %1 %2 %3 %4 %5
if errorlevel 1 (echo It did not work: see above.) else echo Done: copy the files of "%~dp0out" to games\pinedra\outrun2 on the MiSTer's card.
:end
echo.
pause
