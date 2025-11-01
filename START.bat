@echo off
title SIKA - Iniciador
color 0A

echo ========================================
echo      SIKA - Bot Conversacional
echo ========================================
echo.

echo Iniciando servidores...
echo.

REM Iniciar backend en nueva ventana
start "SIKA Backend" cmd /k "cd backend && run.bat"

REM Esperar 2 segundos
timeout /t 2 /nobreak >nul

REM Iniciar frontend en nueva ventana
start "SIKA Frontend" cmd /k "cd frontend && run.bat"

echo.
echo ========================================
echo  Servidores iniciados correctamente
echo ========================================
echo.
echo  Backend:  http://localhost:8000
echo  Frontend: http://localhost:5173
echo.
echo Presiona cualquier tecla para cerrar esta ventana...
pause >nul
