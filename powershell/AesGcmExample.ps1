# AES-256-GCM authenticated encryption with a fresh 96-bit CSPRNG nonce and AAD.
$ErrorActionPreference = "Stop"

$key = [System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32)
$nonce = [System.Security.Cryptography.RandomNumberGenerator]::GetBytes(12)
$aad = [System.Text.Encoding]::UTF8.GetBytes("app=v3;purpose=reference")
$plaintext = [System.Text.Encoding]::UTF8.GetBytes("confidential data")

$aesGcm = [System.Security.Cryptography.AesGcm]::new($key, 16)
try {
    $ciphertext = New-Object byte[] $plaintext.Length
    $tag = New-Object byte[] 16

    $aesGcm.Encrypt($nonce, $plaintext, $ciphertext, $tag, $aad)

    $decrypted = New-Object byte[] $ciphertext.Length
    $aesGcm.Decrypt($nonce, $ciphertext, $tag, $decrypted, $aad)

    $recovered = [System.Text.Encoding]::UTF8.GetString($decrypted)
    if ($recovered -ne "confidential data") {
        throw "AES-256-GCM round-trip mismatch"
    }

    # Verify tamper rejection
    $tamperedTag = $tag.Clone()
    $tamperedTag[0] = $tamperedTag[0] -bxor 0xFF
    $rejected = $false
    try {
        $aesGcm.Decrypt($nonce, $ciphertext, $tamperedTag, $decrypted, $aad)
    } catch [System.Security.Cryptography.AuthenticationTagMismatchException] {
        $rejected = $true
    }
    if (-not $rejected) {
        throw "AES-256-GCM failed to reject tampered tag"
    }

    Write-Host "AesGcmExample (PowerShell .NET) round-trip OK; tampering rejected; ct=$([Convert]::ToHexString($ciphertext))"
} finally {
    $aesGcm.Dispose()
}
