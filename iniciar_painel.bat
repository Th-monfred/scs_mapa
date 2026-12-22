@echo off
chcp 65001 >nul
title Painel de São Caetano do Sul
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" (
    echo Não encontrei o ambiente .venv nesta pasta.
    pause
    exit /b 1
)

"%PY%" -c "import streamlit, plotly" 2>nul
if errorlevel 1 (
    echo Primeira vez: instalando o que o painel precisa. Pode levar alguns minutos.
    "%PY%" -m pip install -r painel\requirements.txt
    if errorlevel 1 (
        echo A instalação falhou. Confira a internet e tente de novo.
        pause
        exit /b 1
    )
)

echo Abrindo o painel no navegador. Para encerrar, feche esta janela.
"%PY%" -m streamlit run painel\app.py
pause
