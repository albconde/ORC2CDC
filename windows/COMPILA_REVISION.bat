@echo off
chcp 65001 >nul
title Outrun DC Clasica: compila esta revision
cd /d "%~dp0"
rem Arrastra tu disc.gdi encima, o doble clic: usa el ultimo disco que hizo este programa o te lo pide
"%~dp0programa\python\python.exe" "%~dp0programa\compila_revision.py" %*
echo.
pause
