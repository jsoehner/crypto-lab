# Native SLH-DSA-SHA2-128f (NIST FIPS 205) stateless hash-based digital signatures on .NET 10+/11+.
$ErrorActionPreference = "Stop"

if (-not [System.Security.Cryptography.SlhDsa]::IsSupported) {
    throw "SlhDsa is not supported on this .NET / OS runtime."
}

$slh = [System.Security.Cryptography.SlhDsa]::GenerateKey([System.Security.Cryptography.SlhDsaAlgorithm]::SlhDsaSha2_128f)
try {
    $pubBytes = $slh.ExportSlhDsaPublicKey()
    $message = [System.Text.Encoding]::UTF8.GetBytes("high-assurance root artifact signed with SLH-DSA FIPS 205")
    $context = [System.Text.Encoding]::UTF8.GetBytes("crypto-lab:slh-dsa:v3")

    $signature = $slh.SignData($message, $context)

    $pubSlh = [System.Security.Cryptography.SlhDsa]::ImportSlhDsaPublicKey([System.Security.Cryptography.SlhDsaAlgorithm]::SlhDsaSha2_128f, $pubBytes)
    try {
        if (-not $pubSlh.VerifyData($message, $signature, $context)) {
            throw "SLH-DSA valid signature failed verification"
        }
        $tampered = [System.Text.Encoding]::UTF8.GetBytes("tampered root artifact")
        if ($pubSlh.VerifyData($tampered, $signature, $context)) {
            throw "SLH-DSA failed to reject tampered message"
        }
    } finally {
        $pubSlh.Dispose()
    }

    Write-Host "SlhDsaExample (PowerShell native FIPS 205) OK pk=$($pubBytes.Length)B sig=$($signature.Length)B"
} finally {
    $slh.Dispose()
}
