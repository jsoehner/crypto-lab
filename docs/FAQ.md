# Frequently Asked Questions (FAQ)

## 1. Why is ECDSA P-256 (`secp256r1`) now disallowed in `crypto-lab v3.0.0`?
In late 2026, two converging actions ended ECDSA P-256's status as an acceptable default:
- **NISTIR 8547 (October 2026)** formally scheduled deprecation (2030) and disallowance (2035) of quantum-vulnerable classical public-key algorithms, including ECDSA P-256 and RSA-3072, with accelerated review underway.
- **Immediate Ecosystem Distrust (Early 2027):** Microsoft Windows removes trust in ECDSA P-256 root certificates starting **February 23, 2027**, and Google Chrome & Microsoft Edge stop trusting certificate chains containing any ECDSA P-256 CA key starting **March 15, 2027**.

As a result, `crypto-lab v3.0.0` enforces a **minimum 384-bit elliptic curve floor** (`P-384` / `P-521`) strictly for transitional classical bridges paired with PQC, and programmatically rejects `P-256`, `secp256k1`, `P-224`, and `P-192`.

## 2. Why are ALL elliptic curves below 384 bits disallowed?
When a classical elliptic curve is still required for interoperability (for example, in a Dual-Signing transition bundle alongside `ML-DSA-65`), using a 256-bit curve fails both the 2027 browser/OS trust cutoffs and CNSA 2.0 classical margin guidelines. Requiring `>=384-bit` curves (`secp384r1` / `secp521r1` with `SHA-384`) ensures any transitional bridge remains trusted while teams complete full cutover to `ML-DSA-65` (FIPS 204) and `SLH-DSA` (FIPS 205).

## 3. Why do `X25519`, `Ed25519`, and `RSA-3072` examples still exist in the repo?
They are retained **strictly for side-by-side educational comparison and migration benchmarking** so developers can see exact "Before vs. After" implementations. They are explicitly flagged as **Quantum-Vulnerable (Migration Target)** in the README, CBOM audit, and `docs/security/PQC_MIGRATION_ASSESSMENT.md`.

## 4. What changed in Python to unlock native PQC?
Upgrading to **`cryptography>=51.0.1`** (backed by **OpenSSL 3.5+ / 4.0.3**) natively exposes `cryptography.hazmat.primitives.asymmetric.mlkem` (`MLKEM768*`, `MLKEM1024*`) and `mldsa` (`MLDSA44*`, `MLDSA65*`, `MLDSA87*`) without requiring external C wrappers like `liboqs-python`.

## 5. What changed in PowerShell / .NET to unlock native PQC?
**PowerShell 7.7+** running on **`.NET 10+ / 11+`** (paired with OS OpenSSL 3.5+/4.0 on Linux or PQC-enabled Windows CNG) natively exposes `System.Security.Cryptography.MLKem`, `MLDsa`, and `SlhDsa`. All three (`FIPS 203`, `204`, `205`) are now implemented in `powershell/` and verified by `powershell/TestCrypto.ps1`.

## 6. What broke when upgrading `@noble/post-quantum` from `0.4.1` to `0.8.0`?
In `@noble/post-quantum >= 0.5.0` (including `0.8.0`), the signature argument order was standardized to match `@noble/curves` and WebCrypto:
- **Old (`0.4.x`):** `ml_dsa65.sign(secretKey, message)` and `ml_dsa65.verify(publicKey, message, signature)`
- **New (`0.8.0`):** `ml_dsa65.sign(message, secretKey, { context })` and `ml_dsa65.verify(signature, message, publicKey, { context })`

Additionally, `0.8.0` enforces strict sub-path imports (`@noble/post-quantum/ml-kem.js`, `/ml-dsa.js`, `/slh-dsa.js`) and supports FIPS 204/205 `context` domain-separation strings.

## 7. How do I run the full multi-language test suite locally and in CI?
- **Python:** `python3 -m unittest discover -s python -p 'test_*.py' -v`
- **Java 25:** `./java/run_all.sh && java -ea -cp java/out org.example.crypto.TestCrypto`
- **JavaScript:** `npm --prefix javascript test`
- **PowerShell 7.7+:** `pwsh -NoProfile -File powershell/TestCrypto.ps1`
- **All Demos:** `./demo_langs.sh all`
- **CI/CD:** `.github/workflows/ci-tests.yml` runs all four runtimes on every push/PR, and `.github/workflows/verify.yml` runs `jsoehner/jsi-build-verify` (`v1.0.5`, `commit_mode: auto`) on weekly schedule or manual dispatch (requires `GEMINI_API_KEY` in GitHub Actions Secrets).
