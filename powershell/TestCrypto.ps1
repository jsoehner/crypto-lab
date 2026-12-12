# Comprehensive PowerShell (.NET 10+/11+) test suite for classical + PQC + ECC >=384-bit policy.
$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$passed = 0

function Assert-True {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) {
        throw "ASSERTION FAILED: $Message"
    }
}

function Invoke-TestCase {
    param([string]$Name, [scriptblock]$Body)
    & $Body
    $script:passed++
    Write-Host "  [PASS] $Name"
}

Write-Host "Running PowerShell (.NET $([System.Environment]::Version)) Crypto Test Suite..."

Invoke-TestCase "AesGcmExample.ps1 round-trip and tamper rejection" {
    & "$scriptDir/AesGcmExample.ps1" | Out-Null
}

Invoke-TestCase "MlKemExample.ps1 (FIPS 203 ML-KEM-768 + HKDF-SHA-384 + AES-256-GCM)" {
    & "$scriptDir/MlKemExample.ps1" | Out-Null
}

Invoke-TestCase "MlDsaExample.ps1 (FIPS 204 ML-DSA-65 + context & tamper rejection)" {
    & "$scriptDir/MlDsaExample.ps1" | Out-Null
}

Invoke-TestCase "SlhDsaExample.ps1 (FIPS 205 SLH-DSA-SHA2-128f + tamper rejection)" {
    & "$scriptDir/SlhDsaExample.ps1" | Out-Null
}

Invoke-TestCase "ML-KEM-768 decapsulation with wrong private key yields different secret" {
    $k1 = [System.Security.Cryptography.MLKem]::GenerateKey([System.Security.Cryptography.MLKemAlgorithm]::MLKem768)
    $k2 = [System.Security.Cryptography.MLKem]::GenerateKey([System.Security.Cryptography.MLKemAlgorithm]::MLKem768)
    try {
        [byte[]]$ct = $null
        [byte[]]$ss1 = $null
        $k1.Encapsulate([ref]$ct, [ref]$ss1)
        $ssWrong = $k2.Decapsulate($ct)
        Assert-True (-not [System.Security.Cryptography.CryptographicOperations]::FixedTimeEquals($ss1, $ssWrong)) "Wrong ML-KEM key should not recover shared secret"
    } finally {
        $k1.Dispose()
        $k2.Dispose()
    }
}

Invoke-TestCase "ECC >=384-bit policy check disallows nistP256 and allows nistP384" {
    $approvedCurves = @("nistP384", "nistP521")
    $testCurve = {
        param([string]$CurveName)
        if ($approvedCurves -notcontains $CurveName) {
            throw [System.ArgumentException]::new("Disallowed elliptic curve '$CurveName': minimum 384-bit curve required (P-256 disallowed).")
        }
        return [System.Security.Cryptography.ECDsa]::Create([System.Security.Cryptography.ECCurve]::CreateFromFriendlyName($CurveName))
    }

    $rejected = $false
    try {
        & $testCurve "nistP256"
    } catch [System.ArgumentException] {
        $rejected = $true
    }
    Assert-True $rejected "nistP256 must be rejected by >=384-bit ECC policy"

    $p384 = & $testCurve "nistP384"
    try {
        Assert-True ($p384.KeySize -ge 384) "Approved transitional curve must be >= 384 bits"
    } finally {
        $p384.Dispose()
    }
}

Write-Host "All $passed PowerShell crypto tests passed!"
