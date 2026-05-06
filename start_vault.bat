@echo off
cd /d "%~dp0"

:: Activate virtual environment
call "C:\Users\burger.ty\Downloads\automate\bot\env\Scripts\activate"

:: Install required library (ครั้งแรกหรือเครื่องใหม่)
echo [*] Checking dependencies...
pip install cryptography --quiet

:: Run vault
echo [*] Starting Vault...
python vault_main_gui.py

pause
