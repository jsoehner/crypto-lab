# Native ML-KEM-768 (NIST FIPS 203) + HKDF-SHA-384 + AES-256-GCM (KEM-DEM) on .NET 10+/11+.
$ErrorActionPreference = "Stop"

if (-not [System.Security.Cryptography.MLKem]::IsSupported) {
    throw "MLKem is not supported on this .NET / OS runtime."
}

$kem = [System.Security.Cryptography.MLKem]::GenerateKey([System.Security.Cryptography.MLKemAlgorithm]::MLKem768)
try {
    $encapKeyBytes = $kem.ExportEncapsulationKey()
    $pubKem = [System.Security.Cryptography.MLKem]::ImportEncapsulationKey([System.Security.Cryptography.MLKemAlgorithm]::MLKem768, $encapKeyBytes)
    try {
        [byte[]]$kemCiphertext = $null
        [byte[]]$senderSecret = $null
        $pubKem.Encapsulate([ref]$kemCiphertext, [ref]$senderSecret)
    } finally {
        $pubKem.Dispose()
    }

    $receiverSecret = $kem.Decapsulate($kemCiphertext)
    if (-not [System.Security.Cryptography.CryptographicOperations]::FixedTimeEquals($senderSecret, $receiverSecret)) {
        throw "ML-KEM-768 shared secret mismatch"
    }

    # Derive AES-256-GCM key via HKDF-SHA-384
    $salt = [System.Security.Cryptography.RandomNumberGenerator]::GetBytes(16)
    $info = [System.Text.Encoding]::UTF8.GetBytes("crypto-lab:ml-kem-768:aes-256-gcm:v3")
    $aesKey = [System.Security.Cryptography.HKDF]::DeriveKey(
        [System.Security.Cryptography.HashAlgorithmName]::SHA384,
        $senderSecret,
        32,
        $salt,
        $info
    )

    $nonce = [System.Security.Cryptography.RandomNumberGenerator]::GetBytes(12)
    $aad = [System.Text.Encoding]::UTF8.GetBytes("crypto-lab=v3;alg=ML-KEM-768")
    $plaintext = [System.Text.Encoding]::UTF8.GetBytes("post-quantum ML-KEM-768 PowerShell payload")
    $ciphertext = New-Object byte[] $plaintext.Length
    $tag = New-Object byte[] 16

    $aesGcm = [System.Security.Cryptography.AesGcm]::new($aesKey, 16)
    try {
        $aesGcm.Encrypt($nonce, $plaintext, $ciphertext, $tag, $aad)
        $recovered = New-Object byte[] $ciphertext.Length
        $aesGcm.Decrypt($nonce, $ciphertext, $tag, $recovered, $aad)
        if ([System.Text.Encoding]::UTF8.GetString($recovered) -ne "post-quantum ML-KEM-768 PowerShell payload") {
            throw "ML-KEM-768 KEM-DEM round-trip mismatch"
        }
    } finally {
        $aesGcm.Dispose()
    }

    Write-Host "MlKemExample (PowerShell native FIPS 203) OK pk=$($encapKeyBytes.Length)B ct=$($kemCiphertext.Length)B ss=$($senderSecret.Length)B"
} finally {
    $kem.Dispose()
}
