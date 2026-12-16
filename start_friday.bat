@echo off
cd /d "%~dp0"
call venv\Scripts\activate
tasklist | find /i "ollama" >nul || start "" /min ollama serve
start "" /min cmd /c "streamlit run dashboard.py"
python main.py