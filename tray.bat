@echo off
:: Abre o Blue Media Down ja minimizado na bandeja (sem console).
:: Reaproveita o bluemedia.bat (cria/valida .venv e desacopla do terminal).
call "%~dp0bluemedia.bat" --tray
exit /b 0
