"""Hybrid X25519 + ML-KEM-768 key establishment with HKDF-SHA-384 and AES-256-GCM.

Combines classical ECDH (X25519) with post-quantum ML-KEM-768 (FIPS 203) so
confidentiality holds as long as at least one primitive remains unbroken.
"""

from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import mlkem, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from crypto_support import random_bytes

NONCE_LEN = 12
SALT_LEN = 16
HYBRID_INFO = b"crypto-lab:hybrid-x25519-mlkem768-aes256gcm:v3"


@dataclass(frozen=True)
class HybridKeyPair:
    x25519_private: x25519.X25519PrivateKey
    mlkem_private: mlkem.MLKEM768PrivateKey

    @property
    def x25519_public(self) -> x25519.X25519PublicKey:
        return self.x25519_private.public_key()

    @property
    def mlkem_public(self) -> mlkem.MLKEM768PublicKey:
        return self.mlkem_private.public_key()


@dataclass(frozen=True)
class HybridEnvelope:
    ephemeral_x25519_public_bytes: bytes
    mlkem_ciphertext: bytes
    salt: bytes
    nonce: bytes
    ciphertext_and_tag: bytes


def generate_hybrid_keypair() -> HybridKeyPair:
    return HybridKeyPair(
        x25519_private=x25519.X25519PrivateKey.generate(),
        mlkem_private=mlkem.MLKEM768PrivateKey.generate(),
    )


def derive_hybrid_key(
    x25519_secret: bytes,
    mlkem_secret: bytes,
    salt: bytes,
    info: bytes = HYBRID_INFO,
) -> bytes:
    """Combine classical and PQC shared secrets via HKDF-SHA-384."""
    combined_ikm = x25519_secret + mlkem_secret
    return HKDF(
        algorithm=hashes.SHA384(),
        length=32,
        salt=salt,
        info=info,
    ).derive(combined_ikm)


def seal_hybrid(
    recipient_x25519_public: x25519.X25519PublicKey,
    recipient_mlkem_public: mlkem.MLKEM768PublicKey,
    plaintext: bytes,
    aad: bytes,
) -> HybridEnvelope:
    ephemeral_x25519 = x25519.X25519PrivateKey.generate()
    x25519_secret = ephemeral_x25519.exchange(recipient_x25519_public)
    mlkem_secret, mlkem_ct = recipient_mlkem_public.encapsulate()

    salt = random_bytes(SALT_LEN)
    nonce = random_bytes(NONCE_LEN)
    aes_key = derive_hybrid_key(x25519_secret, mlkem_secret, salt)
    ciphertext_and_tag = AESGCM(aes_key).encrypt(nonce, plaintext, aad)
    return HybridEnvelope(
        ephemeral_x25519_public_bytes=ephemeral_x25519.public_key().public_bytes_raw(),
        mlkem_ciphertext=mlkem_ct,
        salt=salt,
        nonce=nonce,
        ciphertext_and_tag=ciphertext_and_tag,
    )


def open_hybrid(
    recipient_keys: HybridKeyPair,
    envelope: HybridEnvelope,
    aad: bytes,
) -> bytes:
    ephemeral_pub = x25519.X25519PublicKey.from_public_bytes(envelope.ephemeral_x25519_public_bytes)
    x25519_secret = recipient_keys.x25519_private.exchange(ephemeral_pub)
    mlkem_secret = recipient_keys.mlkem_private.decapsulate(envelope.mlkem_ciphertext)
    aes_key = derive_hybrid_key(x25519_secret, mlkem_secret, envelope.salt)
    return AESGCM(aes_key).decrypt(envelope.nonce, envelope.ciphertext_and_tag, aad)


def main() -> None:
    recipient = generate_hybrid_keypair()
    plaintext = b"hybrid X25519 + ML-KEM-768 confidential message"
    aad = b"crypto-lab=v3;alg=X25519+ML-KEM-768"

    envelope = seal_hybrid(recipient.x25519_public, recipient.mlkem_public, plaintext, aad)
    recovered = open_hybrid(recipient, envelope, aad)
    assert recovered == plaintext
    print(
        f"HybridKemExample (Python native X25519+ML-KEM-768) OK "
        f"x25519Pk={len(envelope.ephemeral_x25519_public_bytes)}B "
        f"mlkemCt={len(envelope.mlkem_ciphertext)}B"
    )


if __name__ == "__main__":
    main()
