# PQC Upgrade Path Support & Blockers Report

**Last Verified:** 2026-12-12 | **Version:** `3.0.0`

## Purpose

This report documents what Post-Quantum Cryptography (PQC) upgrades are natively supported **today** across every language runtime in `crypto-lab` and tracks any remaining ecosystem gaps (such as `SLH-DSA` in standard Java JCA or older LTS runtimes).

## Current vs. Future Support Dashboard (`v3.0.0`)

| Language / Runtime | Tested Version | Classical Asymmetric (Migration Target) | ML-KEM-768 (FIPS 203) | Hybrid X25519 + ML-KEM-768 | ML-DSA-65 (FIPS 204) | SLH-DSA (FIPS 205) | Remaining Gap / Notes |
|---|---|---|---|---|---|---|---|
| **Python** | Python `3.15.2` / `cryptography 51.0.1` (`OpenSSL 4.0.3`) | `X25519`, `Ed25519`, `RSA-3072`, `P-384` bridge | 🟢 **Native** (`mlkem.MLKEM768*`) | 🟢 **Native** (`X25519` + `ML-KEM-768`) | 🟢 **Native** (`mldsa.MLDSA65*` + P-384 Dual-Sign) | 🟡 Pending upstream PyCA binding | Unlocked in `v3.0.0`! Requires `cryptography>=51.0.1` (OpenSSL 3.5+/4.0). |
| **PowerShell (.NET)** | PowerShell `7.7.1` / `.NET 11.0.1` | `AesGcm`, `P-384` policy check | 🟢 **Native** (`MLKem.MLKem768`) | 🟡 Composable via `ECDiffieHellman` + `MLKem` | 🟢 **Native** (`MLDsa.MLDsa65`) | 🟢 **Native** (`SlhDsa.SlhDsaSha2_128f`) | Unlocked in `v3.0.0`! Requires `.NET 10+/11+` + OS OpenSSL 3.5+/4.0 or Windows CNG. |
| **Java** | OpenJDK `25.0.5.1` | `X25519`, `Ed25519`, `RSA-3072`, `P-384` bridge | 🟢 **Native** (JEP 496) | 🟢 **Native** (`X25519` + `ML-KEM-768`) | 🟢 **Native** (JEP 497 + P-384 Dual-Sign) | 🔴 Blocked in std JCA (Needs Bouncy Castle) | Standard JCA lacks `SLH-DSA`; LTS `< JDK 24` lacks all native PQC. |
| **JavaScript (Node.js)** | Node.js `v22.23.2` / `@noble/post-quantum 0.8.0` | `X25519`, `P-384` bridge (`node:crypto`) | 🟡 **Audited JS** (`@noble/post-quantum`) | 🟡 **Audited JS** (`node:crypto` + `@noble`) | 🟡 **Audited JS** (`@noble` + P-384 Dual-Sign) | 🟡 **Audited JS** (`@noble/post-quantum`) | `node:crypto` stdlib awaits OpenSSL 3.5+ PQC bindings; `@noble/post-quantum@0.8.0` adds FIPS 204/205 context support. |

## Multi-Runtime PQC Architecture (`v3.0.0`)

```mermaid
flowchart LR
    subgraph Disallowed["Disallowed Legacy (<384-bit ECC)"]
        P256["ECDSA P-256 / secp256r1<br/>(Distrusted Feb/Mar 2027)"]
        WEAK["P-224 / P-192 / secp256k1"]
    end

    subgraph Gate["v3.0.0 Cryptographic Policy Gate"]
        POL["Enforce >=384-bit ECC Floor<br/>+ NIST FIPS 203 / 204 / 205"]
    end

    subgraph Runtimes["All 4 Runtimes Now PQC-Capable"]
        PY["Python 3.15 + cryptography 51.0.1<br/>Native ML-KEM-768, Hybrid KEM, ML-DSA-65 + P-384"]
        PS["PowerShell 7.7 + .NET 11.0.1<br/>Native MLKem, MLDsa, SlhDsa"]
        JV["Java 25 (OpenJDK 25.0.5)<br/>Native JEP 496 ML-KEM, JEP 497 ML-DSA + P-384"]
        JS["Node.js 22 + @noble/post-quantum 0.8.0<br/>ML-KEM-768, Hybrid KEM, ML-DSA-65, SLH-DSA"]
    end

    Disallowed -->|"Blocked by policy & tests"| Gate
    Gate --> Runtimes
```

## Runtime Unlock Details

### 1. Python (`cryptography>=51.0.1` + OpenSSL 4.0.3) — 🟢 UNLOCKED
- **Previous Status (`v2.0.0`):** 🔴 Blocked — `cryptography 50.0.0` lacked reference implementations in `crypto-lab`.
- **Current Status (`v3.0.0`):** Native `MLKEM768PrivateKey` / `MLKEM768PublicKey` (FIPS 203) and `MLDSA65PrivateKey` / `MLDSA65PublicKey` (FIPS 204, with `context` and `sign_mu`/`verify_mu`) are implemented and tested in `python/ml_kem_example.py`, `python/hybrid_kem_example.py`, and `python/ml_dsa_example.py`.

### 2. PowerShell 7.7.1 (`.NET 11.0.1`) — 🟢 UNLOCKED
- **Previous Status (`v2.0.0`):** 🔴 Blocked — `pwsh` was not installed and `.NET 8/9` lacked native PQC types.
- **Current Status (`v3.0.0`):** `[System.Security.Cryptography.MLKem]::IsSupported`, `MLDsa::IsSupported`, and `SlhDsa::IsSupported` all return `True` on Fedora 45 / `.NET 11.0.1`. Full FIPS 203/204/205 examples and `powershell/TestCrypto.ps1` are now active.

### 3. JavaScript (Node.js 22 + `@noble/post-quantum@0.8.0`) — 🟡 UPGRADED
- Upgraded from `@noble/post-quantum@0.4.1` to `0.8.0`.
- Adapted to the `0.8.0` argument order (`sign(message, secretKey, opts)` / `verify(signature, message, publicKey, opts)`), enabled FIPS 204/205 domain-separation `context`, upgraded KDFs to `HKDF-SHA-384`, and added `P-384` Dual-Signing + `>=384-bit` ECC policy guards.

### 4. Java (`OpenJDK 25.0.5.1`) — 🟢 ENHANCED
- Native JEP 496 (`ML-KEM-768`) and JEP 497 (`ML-DSA-65`) verified on OpenJDK `25.0.5.1`, enhanced with `>=384-bit` ECC policy enforcement and `ML-DSA-65 + ECDSA-P384` Dual-Signing.
- `SLH-DSA` in Java still requires Bouncy Castle (`BCPQC`) until added to a future JEP.
