@echo off
echo Parando processos na porta 8001...
powershell -Command "Get-NetTCPConnection -LocalPort 8001 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }"
timeout /t 2 /nobreak >nul
echo.
echo Iniciando backend...
call "%~dp0run-backend.bat"
