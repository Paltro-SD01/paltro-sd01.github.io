# ==============================================================================
# PALTRO-SD01 | INTERACTIVE CLOUD SYNC PAT SECRET INSTALLER
# Prompts securely for a Fine-Grained GitHub PAT (never echoed, never written to
# disk) and installs it as PALTRO_SYNC_PAT across all 7 repositories so cloud
# GitHub Actions can rebuild data.js whenever ANY team PC pushes.
# ==============================================================================
$Repos = @(
    "Paltro-SD01/paltro-sd01.github.io",
    "Paltro-SD01/BOCLE",
    "Paltro-SD01/LAB-IQ-150",
    "Paltro-SD01/LAB-IQ-350",
    "Paltro-SD01/HFRR-ADV",
    "Paltro-SD01/B2V2",
    "Paltro-SD01/AIRJET"
)

if (-not (Get-Command "gh" -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] GitHub CLI (gh) is not installed on this PC." -ForegroundColor Red
    exit 1
}

Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "  PALTRO-SD01 | CLOUD COMMAND CENTER SECRET SETUP (PALTRO_SYNC_PAT)" -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "Recommended Fine-Grained PAT permissions on Paltro-SD01 repos:" -ForegroundColor Gray
Write-Host "  - Contents : Read & Write (all 7 repos)" -ForegroundColor Gray
Write-Host "  - Actions  : Read & Write (paltro-sd01.github.io dispatch)" -ForegroundColor Gray
Write-Host ""

$SecurePat = Read-Host -AsSecureString "Paste Fine-Grained GitHub PAT (hidden input)"
$Bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecurePat)
$PlainPat = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($Bstr)

try {
    if ([string]::IsNullOrWhiteSpace($PlainPat)) {
        Write-Host "[ABORTED] Empty token entered." -ForegroundColor Yellow
        exit 1
    }

    foreach ($r in $Repos) {
        Write-Host "Setting PALTRO_SYNC_PAT on $r..." -ForegroundColor Cyan
        $PlainPat | gh secret set PALTRO_SYNC_PAT --repo $r
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [OK] $r" -ForegroundColor Green
        } else {
            Write-Host "  [WARN] Failed setting secret on $r" -ForegroundColor Yellow
        }
    }
    Write-Host "`n✅ Cloud Auto-Rebuild is now ARMED across all 7 repositories!" -ForegroundColor Green
} finally {
    if ($Bstr -ne [IntPtr]::Zero) {
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Bstr)
    }
    $PlainPat = $null
    $SecurePat.Dispose()
}
