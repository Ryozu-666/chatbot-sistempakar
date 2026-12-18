$Root = $PSScriptRoot
if (-not $Root) { $Root = "d:\Chatbot-SistemPakar" }
Set-Location $Root

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host " Menjalankan Backend & Frontend Sekaligus (MotoDoctorAI)" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

npm run dev

