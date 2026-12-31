$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $ScriptDir ".venv"
$Python = Join-Path $VenvDir "Scripts\python.exe"
$Requirements = Join-Path $ScriptDir "requirements.txt"
$Crawler = Join-Path $ScriptDir "crawler.py"
$RepoRoot = (Resolve-Path (Join-Path $ScriptDir "..\..")).Path
$SeedFile = Join-Path $RepoRoot "web111-original.html"

Write-Host ""
Write-Host "=== KHANG AUTO ARCHIVE ENGINE 1.0 ===" -ForegroundColor Cyan
Write-Host "Thu thap noi dung cong khai, uu tien HINH ANH / GIF."
Write-Host "Khong dang nhap, khong vuot xac thuc, khong khai thac may chu."
Write-Host ""

$OutputDir = Read-Host "Thu muc luu (Enter = D:\KHANG-ARCHIVE\WebNgayXua)"
if ([string]::IsNullOrWhiteSpace($OutputDir)) {
    $OutputDir = "D:\KHANG-ARCHIVE\WebNgayXua"
}

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Khong tim thay Python Launcher 'py'. Cai Python 3.10+ va chon Add Python to PATH."
}

if (-not (Test-Path $Python)) {
    Write-Host "[1/3] Tao moi truong Python..." -ForegroundColor Yellow
    py -3 -m venv $VenvDir
}

Write-Host "[2/3] Cai / kiem tra thu vien..." -ForegroundColor Yellow
& $Python -m pip install --disable-pip-version-check -r $Requirements
if ($LASTEXITCODE -ne 0) { throw "Cai thu vien that bai." }

Write-Host "[3/3] Bat dau quet..." -ForegroundColor Yellow
$Arguments = @(
    $Crawler,
    "--start-url", "https://webngayxua.blogspot.com/",
    "--output", $OutputDir,
    "--delay", "1.2",
    "--max-pages", "10000",
    "--max-assets", "30000",
    "--max-file-mb", "100"
)
if (Test-Path $SeedFile) {
    $Arguments += @("--seed-file", $SeedFile)
    Write-Host "Da tim thay seed HTML chinh: $SeedFile" -ForegroundColor Green
}
$ImageIndex = Join-Path $RepoRoot "assets\list-hinh-anh.html"
if (Test-Path $ImageIndex) {
    $Arguments += @("--seed-file-extra", $ImageIndex)
    Write-Host "Da tim thay danh sach thu vien anh: $ImageIndex" -ForegroundColor Green
}
& $Python @Arguments
if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne 130) {
    throw "Crawler ket thuc voi ma loi $LASTEXITCODE. Xem log va 04_REPORTS."
}
Write-Host ""
Write-Host "Hoan tat / tam dung. Kiem tra bao cao trong: $OutputDir\04_REPORTS" -ForegroundColor Green
