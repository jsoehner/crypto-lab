# Crypto Lab

*(Formerly `secure_crypto_reference_examples`)*

Vetted classical and post-quantum (PQC) cryptographic reference implementations in **Python 3.15 (`cryptography>=51.0.1`)**, **PowerShell 7.7+ (`.NET 11+`)**, **Java 25 (`OpenJDK 25.0.5`)**, and **JavaScript (`Node.js 22` + `@noble/post-quantum 0.8.0`)**, paired with Architectural Decision Records (ADRs), automated multi-language CI tests, and SBOM/CBOM supply-chain governance.

**Version:** `3.0.0` (see [CHANGELOG.md](CHANGELOG.md), [PQC Migration Assessment & ECDSA-P256 Deprecation Guide](docs/security/PQC_MIGRATION_ASSESSMENT.md), and [FAQ](docs/FAQ.md))

![Crypto Lab v3.0 Multi-Runtime PQC Migration Architecture](docs/assets/pqc-v3-migration-architecture.jpg)

## Why This Project Exists

Teams migrating to modern cryptography face three urgent problems:
1. **Misconfigured classical primitives** (reused nonces, missing AAD, non-constant-time tag checks, or weak KDFs).
2. **Accelerated ECDSA-P256 deprecation & distrust** (Windows root distrust **Feb 23, 2027**, Chrome/Edge CA distrust **Mar 15, 2027**, NISTIR 8547, and disallowance of all elliptic curves below 384 bits).
3. **Quantum migration blind spots** ("Harvest Now, Decrypt Later" exposure on RSA, X25519, and Ed25519 without visibility into where those primitives live).

## Before vs. After (`v2.0.0` → `v3.0.0`)

| Area | Previously Acceptable (`v2.0.0`) | Now Mandatory (`v3.0.0`) |
|---|---|---|
| **Elliptic Curves** | `ECDSA-P256` (`secp256r1`) & 256-bit curves widely used | **All ECC `< 384-bit` DISALLOWED** (`P-256`, `secp256k1`, `P-224`, `P-192` rejected by policy guards); `P-384` / `P-521` allowed **only** as transitional classical bridges paired with PQC |
| **Digital Signatures** | `Ed25519`, `ECDSA-P256`, `RSA-PSS` | **ML-DSA-65 (FIPS 204)** with domain-separation `context`, **SLH-DSA (FIPS 205)**, or **Dual-Sign (`ML-DSA-65 + ECDSA-P384`)** |
| **Key Establishment** | Standalone `X25519 + HKDF-SHA-256` or `RSA-OAEP` | **Hybrid `X25519 + ML-KEM-768`** or **`ML-KEM-768` (FIPS 203)** with **`HKDF-SHA-384`** + **`AES-256-GCM`** |
| **Runtime PQC Coverage** | Java 25 & Node.js only; Python & PowerShell 🔴 Blocked | **All 4 runtimes 🟢 Unlocked** (`cryptography>=51.0.1` + OpenSSL 4.0; PowerShell 7.7 / `.NET 11`; Java 25; Node 22 + `@noble/post-quantum@0.8.0`) |

See [ADR-015](ADRs/015-ecdsa-p256-deprecation-and-multi-runtime-pqc-migration.md) and [PQC Migration Assessment](docs/security/PQC_MIGRATION_ASSESSMENT.md) for full details and timelines.

## PQC Upgrade Path Dashboard (`v3.0.0`)

See the full [PQC Upgrade Path Support & Blockers Report](docs/security/PQC_UPGRADE_PATH_SUPPORT.md).

| Language / Runtime | Classical Asymmetric | ML-KEM-768 (FIPS 203) | Hybrid X25519 + ML-KEM-768 | ML-DSA-65 (FIPS 204) | SLH-DSA (FIPS 205) | Remaining Gap / Notes |
|---|---|---|---|---|---|---|
| **Python** (`cryptography 51.0.1` / `OpenSSL 4.0.3`) | `X25519`, `Ed25519`, `RSA-3072`, `P-384` bridge | 🟢 Native (`mlkem`) | 🟢 Native | 🟢 Native (`mldsa` + P-384 Dual-Sign) | 🟡 Pending PyCA binding | Unlocked in `v3.0.0` via OpenSSL 3.5+/4.0 |
| **PowerShell** (`7.7.1` / `.NET 11.0.1`) | `AesGcm`, `P-384` policy | 🟢 Native (`MLKem`) | 🟡 Composable | 🟢 Native (`MLDsa`) | 🟢 Native (`SlhDsa`) | Unlocked in `v3.0.0` via `.NET 10+/11+` |
| **Java 25** (`OpenJDK 25.0.5.1`) | `X25519`, `Ed25519`, `RSA-3072`, `P-384` bridge | 🟢 Native (JEP 496) | 🟢 Native | 🟢 Native (JEP 497 + P-384 Dual-Sign) | 🔴 Blocked in std JCA | Standard JCA lacks `SLH-DSA`; LTS `< JDK 24` lacks all PQC |
| **JavaScript** (`Node.js v22.23.2` / `@noble/post-quantum 0.8.0`) | `X25519`, `P-384` bridge | 🟡 `@noble/post-quantum` | 🟡 `node:crypto` + `@noble` | 🟡 `@noble` + P-384 Dual-Sign | 🟡 `@noble/post-quantum` | `node:crypto` stdlib awaits OpenSSL 3.5+ PQC bindings |

## Supported Primitives & PQC Readiness

| Category | Primitive / Standard | Quantum Status | Python | PowerShell (.NET 11) | Java 25 | JavaScript (Node.js) |
|---|---|---|---|---|---|---|
| **PQC Key Encapsulation** | **ML-KEM-768** (FIPS 203) + `HKDF-SHA-384` + `AES-256-GCM` | Post-Quantum Ready | [ml_kem_example.py](python/ml_kem_example.py) | [MlKemExample.ps1](powershell/MlKemExample.ps1) | [MlKemExample.java](java/src/main/java/org/example/crypto/MlKemExample.java) | [ml_kem_example.js](javascript/src/ml_kem_example.js) |
| **Hybrid Key Agreement** | **X25519 + ML-KEM-768** + `HKDF-SHA-384` | Post-Quantum Ready (Hybrid) | [hybrid_kem_example.py](python/hybrid_kem_example.py) | — | [HybridX25519MlKemExample.java](java/src/main/java/org/example/crypto/HybridX25519MlKemExample.java) | [hybrid_kem_example.js](javascript/src/hybrid_kem_example.js) |
| **PQC Digital Signatures & Dual-Sign** | **ML-DSA-65** (FIPS 204) + **P-384** Bridge (P-256 Disallowed) | Post-Quantum Ready | [ml_dsa_example.py](python/ml_dsa_example.py) | [MlDsaExample.ps1](powershell/MlDsaExample.ps1) | [MlDsaExample.java](java/src/main/java/org/example/crypto/MlDsaExample.java) | [ml_dsa_example.js](javascript/src/ml_dsa_example.js) |
| **PQC Hash-Based Signatures** | **SLH-DSA-SHA2-128f** (FIPS 205) | Post-Quantum Ready | — | [SlhDsaExample.ps1](powershell/SlhDsaExample.ps1) | — | [slh_dsa_example.js](javascript/src/slh_dsa_example.js) |
| **Authenticated Encryption** | **AES-256-GCM** (96-bit CSPRNG nonce + AAD) | Grover-Resistant (256-bit) | [aes_gcm_example.py](python/aes_gcm_example.py) | [AesGcmExample.ps1](powershell/AesGcmExample.ps1) | [AesGcmExample.java](java/src/main/java/org/example/crypto/AesGcmExample.java) | [aes_gcm_example.js](javascript/src/aes_gcm_example.js) |
| **Hashing, MAC & KDF** | **SHA-256/384**, **HMAC-SHA-256**, **PBKDF2** | Grover-Resistant | [hashing_example.py](python/hashing_example.py), [hmac_example.py](python/hmac_example.py), [pbkdf2_example.py](python/pbkdf2_example.py) | — | [HashingExample.java](java/src/main/java/org/example/crypto/HashingExample.java), [HmacExample.java](java/src/main/java/org/example/crypto/HmacExample.java), [Pbkdf2Example.java](java/src/main/java/org/example/crypto/Pbkdf2Example.java) | [hashing.js](javascript/src/hashing.js), [hmac_example.js](javascript/src/hmac_example.js) |
| **Key Wrapping & Cloud/Sovereign EKM** | **AES-KW**, **PKCS#8**, Azure/GCP BYOK, CipherTrust & Vault EKM | Sovereign / Grover-Resistant | [aes_key_wrap_example.py](python/aes_key_wrap_example.py), [external_kms_ekm_example.py](python/external_kms_ekm_example.py), [ciphertrust_ekm_example.py](python/ciphertrust_ekm_example.py), [vault_ekm_proxy_example.py](python/vault_ekm_proxy_example.py), [stage3_multi_cloud_ekm_orchestration.py](python/stage3_multi_cloud_ekm_orchestration.py) | — | [AesKeyWrapExample.java](java/src/main/java/org/example/crypto/AesKeyWrapExample.java) | — |
| **Classical Asymmetric (Comparison Only)** | **X25519+HKDF**, **Ed25519**, **RSA-3072 OAEP/PSS** | Quantum-Vulnerable (Migration Target) | [x25519_hkdf_example.py](python/x25519_hkdf_example.py), [ed25519_example.py](python/ed25519_example.py), [rsa_oaep_pss_example.py](python/rsa_oaep_pss_example.py) | — | [X25519HkdfExample.java](java/src/main/java/org/example/crypto/X25519HkdfExample.java), [Ed25519Example.java](java/src/main/java/org/example/crypto/Ed25519Example.java), [RsaOaepPssExample.java](java/src/main/java/org/example/crypto/RsaOaepPssExample.java) | — |

## Quickstart

### Prerequisites
- **Python 3.12+**: `pip install -r python/requirements.txt` (`cryptography>=51.0.1` with OpenSSL 3.5+/4.0)
- **PowerShell 7.7+** (`.NET 10+/11+` for native `MLKem`, `MLDsa`, `SlhDsa`)
- **Java 25+** (OpenJDK 24+ required for built-in `ML-KEM` and `ML-DSA` JCA providers)
- **Node.js 22+**: `cd javascript && npm install` (`@noble/post-quantum@^0.8.0`)

### Run Interactive Demos

```bash
# Bash (python, java, javascript, powershell, both, or all)
./demo_langs.sh all
```

```powershell
# PowerShell
.\demo_langs.ps1 -Choice all
```

### Run Comprehensive Multi-Language Test Suites

```bash
# Python unit tests (classical + native PQC + >=384-bit ECC policy + AST scanner + Cloud/EKM)
python3 -m unittest discover -s python -p 'test_*.py' -v

# Java 25 examples + assertions (CryptoSupport.require + -ea)
./java/run_all.sh
java -ea -cp java/out org.example.crypto.TestCrypto

# JavaScript unit tests (classical + @noble/post-quantum 0.8.0 PQC + >=384-bit ECC policy)
npm --prefix javascript test

# PowerShell (.NET 11+) unit tests (AES-256-GCM + ML-KEM-768 + ML-DSA-65 + SLH-DSA + ECC policy)
pwsh -NoProfile -File powershell/TestCrypto.ps1
```

## Live External KMS Integration (`ctm-ekm-lab` Dependency)

![Sovereign eKMS Control Plane: crypto-lab + ctm-ekm-lab](docs/assets/ekms-control-plane-infographic.jpg)

See the [Three-Stage Sovereign EKM & PQC Workflow Architecture](docs/security/THREE_STAGE_EKM_WORKFLOW.md) for detailed Mermaid flowcharts, runtime sequence diagrams, and KEK lifecycle state machines. When the companion [ctm-ekm-lab](https://github.com/jsoehner/ctm-ekm-lab) service is running and `.env.ciphertrust` is sourced, `crypto-lab` automatically switches from offline simulation to live HTTPS + mTLS mode.

## 🔐 SBOM, CBOM & Automated Build Verification

- **SBOM/CBOM Governance:** Integrates [`jsoehner/jsi-bom-actions`](https://github.com/jsoehner/jsi-bom-actions) ([`.github/workflows/sbom-cbom.yml`](.github/workflows/sbom-cbom.yml)) — see latest report at [`docs/security/CRYPTOGRAPHIC_AUDIT.md`](docs/security/CRYPTOGRAPHIC_AUDIT.md).
- **Automated Build & Functional Verification:** Onboarded to [`jsoehner/jsi-build-verify`](https://github.com/jsoehner/jsi-build-verify) ([`.github/workflows/verify.yml`](.github/workflows/verify.yml), `commit_mode: auto`) — see [`docs/BUILD_VERIFICATION.md`](docs/BUILD_VERIFICATION.md).

## Architectural Decision Records (Latest 4)

See the full decision log (ADR-001 through ADR-015) at [`ADRs/README.md`](ADRs/README.md):

| ADR | Decision | Status | Summary |
| :--- | :--- | :--- | :--- |
| [ADR-015](ADRs/015-ecdsa-p256-deprecation-and-multi-runtime-pqc-migration.md) | ECDSA-P256 Deprecation, >=384-Bit ECC Floor & Multi-Runtime Native PQC (`v3.0.0`) | Accepted | Disallows all ECC `<384-bit` (2027 P-256 distrust), unlocks native Python & PowerShell PQC, upgrades `@noble/post-quantum@0.8.0`, onboards `jsi-build-verify`. |
| [ADR-014](ADRs/014-three-stage-sovereign-ekm-and-unified-governance.md) | Three-Stage Sovereign EKM & Unified `jsi-bom-actions` Governance | Accepted | `v2.0.0` architecture; supersedes inline CI in ADR-009. |
| [ADR-013](ADRs/013-oidc-mtls-ekm-proxy-and-vault-transit-absorption.md) | Absorption of OIDC + mTLS Vault Transit EKM Proxy (`ekm-demo`) | Accepted | Stage 2 Layer-7 OIDC + Layer-4 mTLS Vault Transit pattern. |
| [ADR-012](ADRs/012-sovereign-ekm-integration-and-educational-observability.md) | Sovereign eKMS Integration & Educational Observability | Accepted | Live `ctm-ekm-lab` integration & `[PROBLEM]/[WHAT]/[WHY]` telemetry. |

## FAQ & Contributing

- **Frequently Asked Questions:** See [docs/FAQ.md](docs/FAQ.md) for ECDSA-P256 deprecation deadlines, `<384-bit` ECC policy, runtime PQC prerequisites, and `@noble/post-quantum@0.8.0` migration notes.
- **Contributing:** See [CONTRIBUTING.md](CONTRIBUTING.md) for setup instructions, security rules, and PR requirements.
