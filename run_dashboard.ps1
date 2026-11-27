# PowerShell launcher for UAC System Capacity Dashboard
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  UAC System Capacity & Care Load Analytics Dashboard" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Set-Location -Path $PSScriptRoot
python -m streamlit run app.py
