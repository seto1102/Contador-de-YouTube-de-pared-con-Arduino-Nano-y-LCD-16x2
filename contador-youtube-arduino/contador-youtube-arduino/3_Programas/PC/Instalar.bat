@echo off
title Instalar complementos
py --version
if errorlevel 1 goto sinpython
py -m pip install pyserial google-api-python-client google-auth-oauthlib
if errorlevel 1 goto fallo
echo.
echo Listo. Ya puedes abrir Contador.bat
pause
exit /b
:sinpython
echo.
echo No encuentro Python. Instalalo desde python.org y repite.
pause
exit /b
:fallo
echo.
echo No se han podido instalar. Comprueba tu conexion a internet.
pause
