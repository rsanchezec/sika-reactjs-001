@echo off
echo Iniciando servidor SIKA Backend...
echo.

REM Activar entorno virtual si existe
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
    echo Entorno virtual activado
) else (
    echo ADVERTENCIA: No se encontro entorno virtual
    echo Se recomienda crear uno con: python -m venv venv
    echo.
)

REM Iniciar servidor
python main.py
