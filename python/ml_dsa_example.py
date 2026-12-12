"""Native ML-DSA-65 (NIST FIPS 204) digital signatures and ECDSA-P256 deprecation transition.

Demonstrates:
1. Pure ML-DSA-65 signing and verification with FIPS 204 domain-separation context.
2. Dual-Signing transition (ML-DSA-65 + classical ECDSA-P384) replacing deprecated
   ECDSA-P256 ahead of the Feb/Mar 2027 Windows/Chrome/Edge CA distrust deadlines
   and NISTIR 8547 deprecation milestones.
"""

from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, mldsa

DEFAULT_CONTEXT = b"crypto-lab:ml-dsa-65:v3"


@dataclass(frozen=True)
class DualSignatureBundle:
    mldsa_signature: bytes
    ecdsa_p384_signature: bytes


def generate_keypair() -> mldsa.MLDSA65PrivateKey:
    return mldsa.MLDSA65PrivateKey.generate()


def sign(
    private_key: mldsa.MLDSA65PrivateKey,
    message: bytes,
    context: bytes | None = DEFAULT_CONTEXT,
) -> bytes:
    return private_key.sign(message, context=context)


def verify(
    public_key: mldsa.MLDSA65PublicKey,
    message: bytes,
    signature: bytes,
    context: bytes | None = DEFAULT_CONTEXT,
) -> bool:
    try:
        public_key.verify(signature, message, context=context)
        return True
    except InvalidSignature:
        return False


MIN_ECC_KEY_BITS = 384
APPROVED_TRANSITIONAL_CURVES = (ec.SECP384R1, ec.SECP521R1)


def assert_approved_elliptic_curve(curve: ec.EllipticCurve) -> None:
    """Enforce >=384-bit ECC minimum; disallow P-256 (secp256r1) and weaker curves."""
    if curve.key_size < MIN_ECC_KEY_BITS or not isinstance(curve, APPROVED_TRANSITIONAL_CURVES):
        raise ValueError(
            f"Disallowed elliptic curve '{curve.name}' ({curve.key_size}-bit): "
            f"curves below {MIN_ECC_KEY_BITS}-bit (including ECDSA P-256 / secp256r1) are disallowed. "
            f"Use ML-DSA-65 (FIPS 204) or a >=384-bit transitional bridge (P-384 / P-521)."
        )


def generate_p384_bridge_keypair(
    curve: ec.EllipticCurve | None = None,
) -> ec.EllipticCurvePrivateKey:
    """Generate a CNSA-aligned >=384-bit ECDSA classical bridge key (never P-256)."""
    selected = curve if curve is not None else ec.SECP384R1()
    assert_approved_elliptic_curve(selected)
    return ec.generate_private_key(selected)


def dual_sign_transition(
    mldsa_private: mldsa.MLDSA65PrivateKey,
    p384_private: ec.EllipticCurvePrivateKey,
    message: bytes,
    context: bytes | None = DEFAULT_CONTEXT,
) -> DualSignatureBundle:
    """Produce both an ML-DSA-65 (PQC) and ECDSA-P384 (classical bridge) signature."""
    return DualSignatureBundle(
        mldsa_signature=sign(mldsa_private, message, context=context),
        ecdsa_p384_signature=p384_private.sign(message, ec.ECDSA(hashes.SHA384())),
    )


def dual_verify_transition(
    mldsa_public: mldsa.MLDSA65PublicKey,
    p384_public: ec.EllipticCurvePublicKey,
    message: bytes,
    bundle: DualSignatureBundle,
    context: bytes | None = DEFAULT_CONTEXT,
) -> bool:
    """Require BOTH post-quantum ML-DSA-65 and classical ECDSA-P384 verification."""
    if not verify(mldsa_public, message, bundle.mldsa_signature, context=context):
        return False
    try:
        p384_public.verify(bundle.ecdsa_p384_signature, message, ec.ECDSA(hashes.SHA384()))
        return True
    except InvalidSignature:
        return False


def main() -> None:
    pqc_sk = generate_keypair()
    pqc_pk = pqc_sk.public_key()
    message = b"quantum-safe release manifest signed with ML-DSA-65"

    sig = sign(pqc_sk, message)
    assert verify(pqc_pk, message, sig)
    assert not verify(pqc_pk, b"tampered", sig)
    assert not verify(pqc_pk, message, sig, context=b"wrong-context")

    # Dual-signing transition replacing deprecated ECDSA-P256
    p384_sk = generate_p384_bridge_keypair()
    bundle = dual_sign_transition(pqc_sk, p384_sk, message)
    assert dual_verify_transition(pqc_pk, p384_sk.public_key(), message, bundle)

    print(
        f"MlDsaExample (Python native FIPS 204 + P-384 Dual-Sign) OK "
        f"pk={len(pqc_pk.public_bytes_raw())}B "
        f"sig={len(sig)}B "
        f"p384Sig={len(bundle.ecdsa_p384_signature)}B"
    )


if __name__ == "__main__":
    main()
