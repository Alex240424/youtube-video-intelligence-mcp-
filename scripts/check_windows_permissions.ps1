# Read-only local credential ACL review. No token contents or identity names are printed.
# Usage: powershell -ExecutionPolicy Bypass -File scripts/check_windows_permissions.ps1 -ClientSecretsPath "$HOME\YouTubeMCP_Private\client.json"
param([string]$ClientSecretsPath = "")
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { Write-Output 'Windows ACL review must run on Windows.'; exit 2 }
$current = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$trusted = @($current, 'S-1-3-4', 'S-1-5-18', 'S-1-5-32-544') # user, SYSTEM, Administrators
$tokenDir = Join-Path $HOME '.config\yt_mcp'
$targets = @(@{Label='Local state directory'; Path=$tokenDir}, @{Label='OAuth token file'; Path=(Join-Path $tokenDir 'tokens.json')})
if ($ClientSecretsPath) {
    $targets += @{Label='OAuth client secrets file'; Path=$ClientSecretsPath}
    $targets += @{Label='OAuth client secrets directory'; Path=(Split-Path -Parent ([System.IO.Path]::GetFullPath($ClientSecretsPath)))}
}
$review = $false
foreach ($target in $targets) {
    try {
        if (-not (Test-Path -LiteralPath $target.Path)) { throw 'missing' }
        $acl = Get-Acl -LiteralPath $target.Path
        $rules = $acl.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier])
        $other = @($rules | Where-Object { $_.AccessControlType -eq 'Allow' -and $trusted -notcontains $_.IdentityReference.Value })
        if ($other.Count -gt 0) {
            Write-Output "$($target.Label): REVIEW REQUIRED ($($other.Count) allow entries outside expected identities)"
            $review = $true
        } else {
            Write-Output "$($target.Label): no unexpected allow entries detected"
        }
    } catch {
        Write-Output "$($target.Label): REVIEW REQUIRED (missing or unreadable ACL)"
        $review = $true
    }
}
Write-Output 'ACL screening only; does not prove effective access, encryption, backup security or absence of administrators. No changes made.'
if ($review) { exit 1 }; exit 0
