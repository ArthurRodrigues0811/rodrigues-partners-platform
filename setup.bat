@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo Rodrigues ^& Partners ^| Supply Intelligence — setup
where python >nul 2>nul
if errorlevel 1 (
  echo Python nao encontrado no PATH. Instale Python 3.11+ e tente novamente.
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Criando ambiente virtual .venv ...
  python -m venv .venv
)

call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
pip install -r requirements.txt

set "PYTHONPATH=%CD%"
echo PYTHONPATH=%PYTHONPATH%
echo Iniciando Streamlit...
streamlit run app.py

endlocal
