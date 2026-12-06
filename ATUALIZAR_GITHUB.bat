@echo off
chcp 65001 >nul
cd /d "%~dp0"
REM Envia pro GitHub as mudancas feitas no portal (site atualiza em ~1 min).
if exist "workflow\atualizar.yml" copy /Y "workflow\atualizar.yml" ".github\workflows\atualizar.yml" >nul
git pull --rebase origin main
git add .
git commit -m "Atualiza portal"
git push
echo.
echo Pronto. Em 1-2 minutos o site ja mostra a versao nova.
pause
