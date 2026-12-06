@echo off
chcp 65001 >nul
cd /d "%~dp0"
REM Envia pro GitHub as mudancas feitas no portal (site atualiza em ~1 min).
if exist "workflow\atualizar.yml" copy /Y "workflow\atualizar.yml" ".github\workflows\atualizar.yml" >nul
git add .
git commit -m "Atualiza portal"
git pull --rebase origin main
git push origin main
echo.
echo Se apareceu "main -> main" acima, deu certo. Em 1-2 minutos o site mostra a versao nova.
pause
