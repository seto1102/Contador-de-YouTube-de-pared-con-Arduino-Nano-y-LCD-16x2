@echo off
title Ajustar visitas de 48 horas
cd /d "%~dp0"
py contador_youtube.py --ajustar
if errorlevel 1 goto fin
echo Se abre el contador...
call Contador.bat
exit /b
:fin
pause
