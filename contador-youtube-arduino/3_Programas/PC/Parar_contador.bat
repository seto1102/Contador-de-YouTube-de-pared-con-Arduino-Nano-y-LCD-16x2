@echo off
title Parar contador
cd /d "%~dp0"
py contador_youtube.py --parar
timeout /t 4 >nul
