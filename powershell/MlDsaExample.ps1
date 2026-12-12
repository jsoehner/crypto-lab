# Native ML-DSA-65 (NIST FIPS 204) digital signatures with domain-separation context on .NET 10+/11+.
$ErrorActionPreference = "Stop"

if (-not [System.Security.Cryptography.MLDsa]::IsSupported) {
    throw "MLDsa is not supported on this .NET / OS runtime."
}

$dsa = [System.Security.Cryptography.MLDsa]::GenerateKey([System.Security.Cryptography.MLDsaAlgorithm]::MLDsa65)
try {
    $pubBytes = $dsa.ExportMLDsaPublicKey()
    $message = [System.Text.Encoding]::UTF8.GetBytes("quantum-safe release manifest signed with ML-DSA-65")
    $context = [System.Text.Encoding]::UTF8.GetBytes("crypto-lab:ml-dsa-65:v3")

    $signature = $dsa.SignData($message, $context)

    $pubDsa = [System.Security.Cryptography.MLDsa]::ImportMLDsaPublicKey([System.Security.Cryptography.MLDsaAlgorithm]::MLDsa65, $pubBytes)
    try {
        if (-not $pubDsa.VerifyData($message, $signature, $context)) {
            throw "ML-DSA-65 valid signature failed verification"
        }
        $tampered = [System.Text.Encoding]::UTF8.GetBytes("tampered manifest")
        if ($pubDsa.VerifyData($tampered, $signature, $context)) {
            throw "ML-DSA-65 failed to reject tampered message"
        }
        $wrongCtx = [System.Text.Encoding]::UTF8.GetBytes("wrong-context")
        if ($pubDsa.VerifyData($message, $signature, $wrongCtx)) {
            throw "ML-DSA-65 failed to reject mismatched context"
        }
    } finally {
        $pubDsa.Dispose()
    }

    Write-Host "MlDsaExample (PowerShell native FIPS 204) OK pk=$($pubBytes.Length)B sig=$($signature.Length)B"
} finally {
    $dsa.Dispose()
}
