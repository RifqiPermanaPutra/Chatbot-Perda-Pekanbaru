@echo off
echo ============================================
echo  Chatbot Perda Kota Pekanbaru
echo  Starting Streamlit Application...
echo ============================================
echo.

REM Aktivasi virtual environment jika ada
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo [OK] Virtual environment activated.
) else (
    echo [INFO] No virtual environment found, using system Python.
)

echo.
echo Starting Streamlit on http://localhost:8501
echo Press Ctrl+C to stop the server.
echo.

streamlit run app/main.py --server.port 8501 --server.address localhost
