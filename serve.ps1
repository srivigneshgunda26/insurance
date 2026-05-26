# ==============================================================================
# Insurance Recommender - Local HTTP Server Launcher (Flask Backend)
# Launches the Python Flask application to serve the static app at http://localhost:8080/
# ==============================================================================

Clear-Host
Write-Host "======================================================================" -ForegroundColor Green
Write-Host " Insurance Advisory Portal - Flask Server Launcher" -ForegroundColor Green
Write-Host " Running backend server via Python Flask..." -ForegroundColor Yellow
Write-Host " Press [Ctrl + C] in this window to stop the server." -ForegroundColor Red
Write-Host "======================================================================" -ForegroundColor Green

.\venv\Scripts\python.exe app.py
