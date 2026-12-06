@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Antes: crie o repositorio vazio "portal-academico" em https://github.com/new
echo.
set /p U=Seu usuario do GitHub: 
if "%U%"=="" exit /b
if not exist ".github\workflows" mkdir ".github\workflows"
copy /Y "workflow\atualizar.yml" ".github\workflows\atualizar.yml" >nul
git init -b main
git config core.autocrlf false
git config user.name "%U%"
git config user.email "%U%@users.noreply.github.com"
git add .
git commit -m "Portal academico"
git remote remove origin 2>nul
git remote add origin https://github.com/%U%/portal-academico.git
git push -u origin main
echo.
echo Se apareceu "main -> main" acima, deu certo! Siga o LEIA_ME.md a partir do passo 2.
pause
