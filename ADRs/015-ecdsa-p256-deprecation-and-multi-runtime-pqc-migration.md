# ADR-015: ECDSA-P256 Deprecation, >=384-Bit ECC Floor, Multi-Runtime Native PQC & Automated Verification (`v3.0.0`)

## Status
Accepted (`2026-12-12`)

## Context
Two major shifts occurred in late 2026 that fundamentally change acceptable cryptographic baselines for `crypto-lab` and production systems:

1. **Accelerated ECDSA-P256 Deprecation & Early-2027 Distrust**:
   - **NISTIR 8547 (October 2026)** formally establishes the federal transition schedule deprecating classical quantum-vulnerable public-key algorithms (including RSA-3072 and ECDSA P-256) after 2030 and disallowing them after 2035, with accelerated re-evaluation underway.
   - **Microsoft Windows** is scheduled to remove trust in ECDSA P-256 root certificates starting **February 23, 2027**.
   - **Google Chrome & Microsoft Edge** are scheduled to distrust certificate chains where any CA key uses ECDSA P-256 starting **March 15, 2027**.
   - **NSA / CNSA 2.0 Guidance** directs immediate acceleration away from legacy 256-bit elliptic curves (outside CNSA suites) toward Post-Quantum Cryptography (FIPS 203/204/205) and >=384-bit classical bridges where interoperability is required.

2. **Native PQC Unlocked Across All Four Repository Runtimes**:
   - **Python**: PyCA `cryptography>=51.0.1` (running on OpenSSL 3.5+/4.0.3) now natively exposes `cryptography.hazmat.primitives.asymmetric.mlkem` (`ML-KEM-768`/`1024`) and `mldsa` (`ML-DSA-44`/`65`/`87`) with FIPS 204 domain-separation `context` support.
   - **PowerShell 7.7+ (`.NET 10+/11+`)**: `System.Security.Cryptography.MLKem`, `MLDsa`, and `SlhDsa` are natively supported (`IsSupported == True`).
   - **JavaScript (Node.js 22)**: `@noble/post-quantum` upgraded from `0.4.1` to `0.8.0` (enforcing strict sub-path imports, updated `(message, secretKey)` / `(signature, message, publicKey)` signatures, and FIPS 204/205 `context` parameters).
   - **Java 25 (`OpenJDK 25.0.5`)**: Continues native JEP 496 (`ML-KEM`) and JEP 497 (`ML-DSA`) support.

## Before vs. After: What Used to Be Acceptable vs. What Must Now Be Considered

| Cryptographic Area | Before (`v2.0.0` / Pre-Late-2026 Acceptable) | Now (`v3.0.0` / Mandatory Consideration) |
| :--- | :--- | :--- |
| **Elliptic Curve Digital Signatures** | `ECDSA-P256` (`secp256r1` / `prime256v1`) widely accepted for TLS CAs, JWTs, and API signing. | **DISALLOWED** for new deployments and CA chains (Windows distrust **Feb 23, 2027**; Chrome/Edge distrust **Mar 15, 2027**; NISTIR 8547). All ECC <384-bit is prohibited. Use **ML-DSA-65 (FIPS 204)** or **Dual-Signing (`ML-DSA-65 + ECDSA-P384`)**. |
| **Classical ECC Bit Strength** | 256-bit curves (`P-256`, `secp256k1`, standalone `Ed25519` / `X25519`) considered sufficient baseline. | **Minimum 384-bit ECC floor** (`secp384r1` / `secp521r1`) **only** as a transitional classical bridge paired with PQC. Standalone classical asymmetric keys are migration backlog items. |
| **Key Establishment (KEM)** | Standalone `X25519 + HKDF-SHA-256` or `RSA-3072 OAEP`. | **Hybrid `X25519 + ML-KEM-768`** or pure **`ML-KEM-768` (FIPS 203)** with **`HKDF-SHA-384`** + **`AES-256-GCM`**. |
| **Digest & KDF Strength** | `SHA-256` / `HKDF-SHA-256` default for all key derivation. | Prefer **`SHA-384` / `SHA-512`** (`HKDF-SHA-384`) for PQC key derivation and signatures to align with CNSA 2.0 and Level 3+ quantum preimage/collision margins. |
| **Python PQC Support** | 🔴 Blocked (`cryptography 50.0.0` lacked native PQC examples). | 🟢 **Native** (`cryptography>=51.0.1` + OpenSSL 3.5+/4.0: `MLKEM768`, `MLDSA65`, Hybrid KEM, Dual-Signing). |
| **PowerShell / .NET PQC Support** | 🔴 Blocked (`pwsh` missing; `.NET 8/9` lacked PQC). | 🟢 **Native** (`PowerShell 7.7+` / `.NET 11+`: `MLKem`, `MLDsa`, `SlhDsa` FIPS 203/204/205). |
| **Signature Domain Separation** | Raw message signing without context parameter. | Use **FIPS 204/205 `context` strings** (e.g., `crypto-lab:ml-dsa-65:v3`) to prevent cross-protocol signature replay. |
| **Build & Deploy Verification** | Manual local verification runs only. | Automated multi-language CI (`ci-tests.yml`) + SHA-pinned **`jsi-build-verify` (`v1.0.5`)** workflow (`verify.yml`, `commit_mode: auto`). |

## Decision
1. **Disallow All Elliptic Curves Below 384 Bits**: Enforce programmatic curve-policy guards (`assert_approved_elliptic_curve` / `assertApprovedEllipticCurve`) across Python, Java 25, JavaScript, and PowerShell tests that reject `P-256` (`secp256r1`/`prime256v1`/`nistP256`), `secp256k1`, `P-224`, and `P-192`. Permit `P-384` (`secp384r1`) and `P-521` (`secp521r1`) strictly as transitional classical bridges paired with `ML-DSA-65`.
2. **Adopt Native PQC Across All Four Runtimes**:
   - Upgrade Python to `cryptography>=51.0.1` and ship native `ml_kem_example.py`, `hybrid_kem_example.py`, and `ml_dsa_example.py` (with P-384 Dual-Signing).
   - Ship native PowerShell `.NET 11+` examples (`MlKemExample.ps1`, `MlDsaExample.ps1`, `SlhDsaExample.ps1`, fixed `AesGcmExample.ps1`) and `TestCrypto.ps1`.
   - Upgrade JavaScript to `@noble/post-quantum@^0.8.0` with FIPS 204/205 `context` support and `HKDF-SHA-384`.
   - Enhance Java 25 `MlDsaExample.java` and `TestCrypto.java` with the >=384-bit ECC guard and Dual-Signing transition.
3. **Update AST/CBOM Governance & Onboard `jsi-build-verify`**:
   - Extend `scripts/scan_crypto_ast.py` to scan `.ps1` files, detect Python/PowerShell native PQC primitives, and flag `ECDSA-P256` with urgent deprecation metadata.
   - Onboard `.github/workflows/verify.yml` pinned to `jsoehner/jsi-build-verify@ce3a27cf355262f209bb6d8f20a50a94be1745f9` (`v1.0.5`) with `commit_mode: auto`.
4. **Major Version Bump (`v3.0.0`)**: Bump `VERSION` and `javascript/package.json` to `3.0.0` to reflect breaking policy enforcement, `@noble/post-quantum@0.8.0` API migration, and universal 4-runtime PQC coverage.

## Consequences
- Existing classical asymmetric examples (`X25519`, `Ed25519`, `RSA-3072`) remain in the repository strictly for side-by-side educational comparison and migration benchmarking, clearly labeled as quantum-vulnerable migration targets.
- Python environments require `cryptography>=51.0.1` (OpenSSL 3.5+/4.0 backend); PowerShell PQC scripts require `.NET 10+/11+` (`PowerShell 7.7+`).
- `.github/workflows/verify.yml` requires the `GEMINI_API_KEY` repository secret to execute automated LLM-backed verification runs on GitHub Actions.
