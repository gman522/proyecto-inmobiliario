@echo off
cd /d "%~dp0"
echo Instalando o verificando librerias (solo tarda la primera vez)...
python -m pip install -r requirements.txt
echo.
echo Abriendo la aplicacion en el navegador...
python -m streamlit run app.py
pause
