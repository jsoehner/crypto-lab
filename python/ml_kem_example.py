"""Native ML-KEM-768 (NIST FIPS 203) key encapsulation and KEM-DEM with AES-256-GCM."""

from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import mlkem
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from crypto_support import constant_time_equal, random_bytes

NONCE_LEN = 12
SALT_LEN = 16
DEM_INFO = b"crypto-lab:ml-kem-768:aes-256-gcm:v3"


@dataclass(frozen=True)
class KemDemEnvelope:
    kem_ciphertext: bytes
    salt: bytes
    nonce: bytes
    ciphertext_and_tag: bytes


def generate_keypair() -> mlkem.MLKEM768PrivateKey:
    return mlkem.MLKEM768PrivateKey.generate()


def encapsulate(public_key: mlkem.MLKEM768PublicKey) -> tuple[bytes, bytes]:
    """Return (shared_secret, kem_ciphertext) using native ML-KEM-768."""
    return public_key.encapsulate()


def decapsulate(private_key: mlkem.MLKEM768PrivateKey, kem_ciphertext: bytes) -> bytes:
    """Recover the 32-byte ML-KEM-768 shared secret."""
    return private_key.decapsulate(kem_ciphertext)


def derive_aes256_key(shared_secret: bytes, salt: bytes, info: bytes = DEM_INFO) -> bytes:
    return HKDF(
        algorithm=hashes.SHA384(),
        length=32,
        salt=salt,
        info=info,
    ).derive(shared_secret)


def seal_kem_dem(
    recipient_public_key: mlkem.MLKEM768PublicKey,
    plaintext: bytes,
    aad: bytes,
) -> KemDemEnvelope:
    shared_secret, kem_ciphertext = encapsulate(recipient_public_key)
    salt = random_bytes(SALT_LEN)
    nonce = random_bytes(NONCE_LEN)
    aes_key = derive_aes256_key(shared_secret, salt)
    ciphertext_and_tag = AESGCM(aes_key).encrypt(nonce, plaintext, aad)
    return KemDemEnvelope(
        kem_ciphertext=kem_ciphertext,
        salt=salt,
        nonce=nonce,
        ciphertext_and_tag=ciphertext_and_tag,
    )


def open_kem_dem(
    recipient_private_key: mlkem.MLKEM768PrivateKey,
    envelope: KemDemEnvelope,
    aad: bytes,
) -> bytes:
    shared_secret = decapsulate(recipient_private_key, envelope.kem_ciphertext)
    aes_key = derive_aes256_key(shared_secret, envelope.salt)
    return AESGCM(aes_key).decrypt(envelope.nonce, envelope.ciphertext_and_tag, aad)


def main() -> None:
    private_key = generate_keypair()
    public_key = private_key.public_key()

    sender_secret, kem_ct = encapsulate(public_key)
    receiver_secret = decapsulate(private_key, kem_ct)
    assert constant_time_equal(sender_secret, receiver_secret)

    plaintext = b"post-quantum ML-KEM-768 KEM-DEM payload"
    aad = b"crypto-lab=v3;alg=ML-KEM-768"
    envelope = seal_kem_dem(public_key, plaintext, aad)
    recovered = open_kem_dem(private_key, envelope, aad)
    assert recovered == plaintext
    print(
        f"MlKemExample (Python native FIPS 203) OK "
        f"pk={len(public_key.public_bytes_raw())}B "
        f"ct={len(envelope.kem_ciphertext)}B "
        f"ss={len(sender_secret)}B"
    )


if __name__ == "__main__":
    main()
