# Post-Quantum Cryptography (PQC) Migration Assessment & ECDSA-P256 Deprecation Guide

**Date:** 2026-12-12 | **Version:** `3.0.0` | **CBOM Scanner:** `scripts/scan_crypto_ast.py` + `jsoehner/jsi-bom-actions`

![Crypto Lab v3.0 Multi-Runtime PQC Migration Architecture](../assets/pqc-v3-migration-architecture.jpg)

## Executive Summary

With `crypto-lab v3.0.0`, **all four language runtimes** (Python, PowerShell/.NET 11, Java 25, and JavaScript/Node.js 22) now provide verified Post-Quantum Cryptography (NIST FIPS 203, 204, and 205) implementations and enforce a **strict >=384-bit minimum elliptic curve floor**, explicitly disallowing **ECDSA P-256 (`secp256r1` / `prime256v1`)** and weaker curves ahead of the early-2027 browser and OS distrust deadlines.

## ECDSA-P256 Deprecation & Distrust Timeline

```mermaid
flowchart LR
    A["Oct 2026<br/>NISTIR 8547 Finalized<br/>Baseline: Deprecate 2030, Disallow 2035"] --> B["Late 2026<br/>NSA / CNSA 2.0 Advisory<br/>Accelerate off P-256 immediately"]
    B --> C["Feb 23, 2027<br/>Microsoft Windows<br/>Removes trust in ECDSA P-256 Root CAs"]
    C --> D["Mar 15, 2027<br/>Google Chrome & Edge<br/>Distrusts CA chains using ECDSA P-256"]
    D --> E["2030–2035<br/>Full Federal Prohibition<br/>Classical RSA / ECC Disallowed"]
```

## Before vs. After: What Used to Be Acceptable vs. What Must Now Be Considered

| Domain | Before (`v2.0.0` / Previously Acceptable) | Now (`v3.0.0` / Mandatory Consideration) | Why the Change Matters |
| :--- | :--- | :--- | :--- |
| **ECDSA P-256 (`secp256r1`)** | Standard default for TLS leaf/CA certificates, JWTs (`ES256`), and API auth. | **DISALLOWED.** Must not be provisioned for new keys, CAs, or signing flows. | Windows removes P-256 root trust **Feb 23, 2027**; Chrome/Edge distrust P-256 CAs **Mar 15, 2027**; NISTIR 8547 deprecates P-256. |
| **Other Elliptic Curves (<384-bit)** | `P-256`, `secp256k1`, `P-224`, and standalone `Ed25519` / `X25519` treated as modern defaults. | **DISALLOWED without higher bit strength or PQC.** Any classical ECC bridge MUST use **>=384-bit curves** (`P-384` / `P-521`). | Enforces CNSA-aligned classical margin during transition while eliminating 128-bit classical curve exposure. |
| **Digital Signatures** | `Ed25519`, `ECDSA-P256`, or `RSA-3072 PSS`. | **ML-DSA-65 (FIPS 204)** or **SLH-DSA (FIPS 205)**; use **Dual-Signing (`ML-DSA-65 + ECDSA-P384`)** where legacy interoperability is required. | Prevents quantum forgery while maintaining transitional verification without relying on P-256. |
| **Key Establishment / PKE** | Standalone `X25519 + HKDF-SHA-256` or `RSA-3072 OAEP`. | **Hybrid `X25519 + ML-KEM-768`** or pure **`ML-KEM-768` (FIPS 203)** KEM-DEM. | Neutralizes "Harvest Now, Decrypt Later" attacks immediately. |
| **KDF & Hash Primitives** | `SHA-256` / `HKDF-SHA-256` everywhere. | **`SHA-384` / `SHA-512`** (`HKDF-SHA-384`, `ECDSA-P384` with `SHA-384`) for PQC and transitional bridges. | Matches NIST Security Level 3 (`ML-KEM-768` / `ML-DSA-65`) and CNSA 2.0 quantum preimage/collision margins. |
| **Signature Context Binding** | Raw payload signing (`sign(sk, msg)`). | **FIPS 204/205 `context` domain separation** (`sign(sk, msg, context=b"...")`). | Eliminates cross-protocol signature replay attacks across services. |
| **Runtime PQC Availability** | Only Java 25 and Node.js (`@noble`) had PQC; Python & PowerShell were 🔴 Blocked. | **All 4 runtimes supported**: Python (`cryptography>=51.0.1`), PowerShell 7.7 (`.NET 11+`), Java 25, Node.js 22 (`@noble/post-quantum@0.8.0`). | Removes language-level blockers to organization-wide PQC adoption. |

## Function-by-Function Migration Matrix (`v3.0.0`)

| Classical Function | Classical Reference (Comparison Only) | Status / Threat | Quantum-Safe Target | `v3.0.0` Reference Implementations |
|---|---|---|---|---|
| **ECDSA P-256 Signatures** | *(Disallowed — no P-256 example permitted)* | **DISALLOWED** (2027 Distrust + Shor) | **ML-DSA-65 (FIPS 204)** or **Dual-Sign (`ML-DSA-65 + ECDSA-P384`)** | [ml_dsa_example.py](../../python/ml_dsa_example.py), [MlDsaExample.java](../../java/src/main/java/org/example/crypto/MlDsaExample.java), [ml_dsa_example.js](../../javascript/src/ml_dsa_example.js), [MlDsaExample.ps1](../../powershell/MlDsaExample.ps1) |
| **Key Agreement** (`X25519 + HKDF`) | `X25519HkdfExample.java`, `x25519_hkdf_example.py` | Quantum-Vulnerable (HNDL) | **Hybrid `X25519 + ML-KEM-768` + `HKDF-SHA-384`** | [hybrid_kem_example.py](../../python/hybrid_kem_example.py), [HybridX25519MlKemExample.java](../../java/src/main/java/org/example/crypto/HybridX25519MlKemExample.java), [hybrid_kem_example.js](../../javascript/src/hybrid_kem_example.js) |
| **Public-Key Encryption** (`RSA-3072 OAEP`) | `RsaOaepPssExample.java`, `rsa_oaep_pss_example.py` | Quantum-Vulnerable (Shor) | **`ML-KEM-768` + `HKDF-SHA-384` + `AES-256-GCM` (KEM-DEM)** | [ml_kem_example.py](../../python/ml_kem_example.py), [MlKemExample.java](../../java/src/main/java/org/example/crypto/MlKemExample.java), [ml_kem_example.js](../../javascript/src/ml_kem_example.js), [MlKemExample.ps1](../../powershell/MlKemExample.ps1) |
| **Root CA / Firmware Signing** | `Ed25519Example.java`, `RsaOaepPssExample.java` | Quantum-Vulnerable (Shor) | **`SLH-DSA-SHA2-128f` (FIPS 205)** | [slh_dsa_example.js](../../javascript/src/slh_dsa_example.js), [SlhDsaExample.ps1](../../powershell/SlhDsaExample.ps1) |
| **Authenticated Encryption** (`AES-256-GCM`) | All 4 runtimes | Grover-Resistant (128-bit PQ) | **Retain `AES-256-GCM`** (96-bit CSPRNG nonce + AAD) | Already quantum-resistant |
| **Hashing & MAC** (`SHA-256/384/512`, `HMAC`) | All 4 runtimes | Grover-Resistant | **Retain `SHA-256+`**, prefer **`SHA-384`/`SHA-512`** for PQC KDFs | Already quantum-resistant |

## Guidance for Development Teams

1. **Eliminate ECDSA-P256 immediately in PKI & TLS chains:** Audit all root/intermediate CAs, code-signing keys, and JWT (`ES256`) issuers before **February 23, 2027 (Windows)** and **March 15, 2027 (Chrome/Edge)**.
2. **Enforce >=384-bit ECC floor in code:** Use policy guards (see `assert_approved_elliptic_curve` / `assertApprovedEllipticCurve`) so CI tests fail immediately if any developer introduces `secp256r1` / `prime256v1` / `nistP256` / `secp256k1`.
3. **Adopt Hybrid KEM first, Dual-Sign for signatures:** Combine `X25519 + ML-KEM-768` with `HKDF-SHA-384` for confidentiality, and `ML-DSA-65 + ECDSA-P384` for transitional signatures.
4. **Budget for PQC artifact sizes:** `ML-KEM-768` public key `1,184 B` / ciphertext `1,088 B`; `ML-DSA-65` public key `1,952 B` / signature `3,309 B`; `SLH-DSA-SHA2-128f` public key `32 B` / signature `17,088 B`.
