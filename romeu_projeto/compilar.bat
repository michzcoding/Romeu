@echo off
chcp 65001 >nul
echo === 1/3 Instalando dependencias ===
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
echo.
echo === 2/3 Compilando (pode demorar alguns minutos) ===
python -m PyInstaller --onefile main.py
echo.
echo === 3/3 Copiando imagens e sons para ao lado do .exe ===
if exist imagens xcopy /E /I /Y imagens dist\imagens
if exist sons xcopy /E /I /Y sons dist\sons
echo.
echo Pronto! O jogo esta na pasta "dist" (main.exe + imagens + sons).
echo Zip a pasta dist inteira para entregar.
pause
