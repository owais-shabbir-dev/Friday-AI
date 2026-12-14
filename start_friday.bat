@echo off
cd /d "C:\Users\Taj Tech\Documents\GitHub\Friday-AI"
call venv\Scripts\activate
tasklist | find /i "ollama" >nul || start "" /min ollama serve
start "" /min cmd /c "streamlit run dashboard.py"
python main.py