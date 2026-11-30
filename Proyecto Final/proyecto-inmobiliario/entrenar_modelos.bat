@echo off
cd /d "%~dp0"
echo Instalando o verificando librerias...
python -m pip install -r app\requirements.txt
echo.
echo Entrenando los modelos (puede tardar 1 a 2 minutos)...
python entrenar_modelos.py > models\log_entrenamiento.txt 2>&1
type models\log_entrenamiento.txt
echo.
echo Listo. Revisa la carpeta models.
pause
