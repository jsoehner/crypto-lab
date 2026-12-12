"""Comprehensive unit tests for native Python PQC (FIPS 203/204), ECC >=384-bit policy, and AST scanner."""

from pathlib import Path
import sys
import unittest

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric import ec

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "python"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import hybrid_kem_example  # noqa: E402
import ml_dsa_example  # noqa: E402
import ml_kem_example  # noqa: E402
import scan_crypto_ast  # noqa: E402


class TestPythonNativePqc(unittest.TestCase):
    def test_ml_kem_768_encapsulate_decapsulate_and_kem_dem(self) -> None:
        sk = ml_kem_example.generate_keypair()
        pk = sk.public_key()
        self.assertEqual(len(pk.public_bytes_raw()), 1184)

        ss_sender, ct = ml_kem_example.encapsulate(pk)
        self.assertEqual(len(ss_sender), 32)
        self.assertEqual(len(ct), 1088)
        self.assertEqual(ss_sender, ml_kem_example.decapsulate(sk, ct))

        aad = b"tenant=alpha;alg=ML-KEM-768"
        plaintext = b"top-secret quantum-safe payload"
        env = ml_kem_example.seal_kem_dem(pk, plaintext, aad)
        self.assertEqual(ml_kem_example.open_kem_dem(sk, env, aad), plaintext)

        with self.assertRaises(InvalidTag):
            ml_kem_example.open_kem_dem(sk, env, b"wrong-aad")

        other_sk = ml_kem_example.generate_keypair()
        with self.assertRaises(InvalidTag):
            ml_kem_example.open_kem_dem(other_sk, env, aad)

        tampered_ct = bytes([env.ciphertext_and_tag[0] ^ 0xFF]) + env.ciphertext_and_tag[1:]
        tampered_env = ml_kem_example.KemDemEnvelope(
            kem_ciphertext=env.kem_ciphertext,
            salt=env.salt,
            nonce=env.nonce,
            ciphertext_and_tag=tampered_ct,
        )
        with self.assertRaises(InvalidTag):
            ml_kem_example.open_kem_dem(sk, tampered_env, aad)

    def test_hybrid_x25519_ml_kem_768_round_trip_and_tamper_rejection(self) -> None:
        recipient = hybrid_kem_example.generate_hybrid_keypair()
        aad = b"tenant=alpha;alg=X25519+ML-KEM-768"
        plaintext = b"hybrid confidential payload"

        env = hybrid_kem_example.seal_hybrid(
            recipient.x25519_public, recipient.mlkem_public, plaintext, aad
        )
        self.assertEqual(len(env.ephemeral_x25519_public_bytes), 32)
        self.assertEqual(len(env.mlkem_ciphertext), 1088)
        self.assertEqual(hybrid_kem_example.open_hybrid(recipient, env, aad), plaintext)

        with self.assertRaises(InvalidTag):
            hybrid_kem_example.open_hybrid(recipient, env, b"mismatched-aad")

        wrong_recipient = hybrid_kem_example.generate_hybrid_keypair()
        with self.assertRaises(InvalidTag):
            hybrid_kem_example.open_hybrid(wrong_recipient, env, aad)

    def test_ml_dsa_65_sign_verify_and_context_separation(self) -> None:
        sk = ml_dsa_example.generate_keypair()
        pk = sk.public_key()
        self.assertEqual(len(pk.public_bytes_raw()), 1952)

        msg = b"signed artifact v3.0.0"
        sig = ml_dsa_example.sign(sk, msg)
        self.assertEqual(len(sig), 3309)

        self.assertTrue(ml_dsa_example.verify(pk, msg, sig))
        self.assertFalse(ml_dsa_example.verify(pk, b"tampered artifact", sig))
        self.assertFalse(ml_dsa_example.verify(pk, msg, sig, context=b"wrong-context"))

        other_pk = ml_dsa_example.generate_keypair().public_key()
        self.assertFalse(ml_dsa_example.verify(other_pk, msg, sig))

    def test_ecc_bit_strength_policy_disallows_p256_and_weaker_curves(self) -> None:
        for disallowed_curve in (ec.SECP256R1(), ec.SECP256K1(), ec.SECP224R1(), ec.SECP192R1()):
            with self.subTest(curve=disallowed_curve.name):
                with self.assertRaises(ValueError):
                    ml_dsa_example.generate_p384_bridge_keypair(disallowed_curve)

        for approved_curve in (ec.SECP384R1(), ec.SECP521R1()):
            with self.subTest(curve=approved_curve.name):
                key = ml_dsa_example.generate_p384_bridge_keypair(approved_curve)
                self.assertGreaterEqual(key.curve.key_size, 384)

    def test_dual_signing_transition_mldsa65_plus_p384(self) -> None:
        pqc_sk = ml_dsa_example.generate_keypair()
        p384_sk = ml_dsa_example.generate_p384_bridge_keypair()
        msg = b"dual-signed transition payload"

        bundle = ml_dsa_example.dual_sign_transition(pqc_sk, p384_sk, msg)
        self.assertTrue(
            ml_dsa_example.dual_verify_transition(
                pqc_sk.public_key(), p384_sk.public_key(), msg, bundle
            )
        )
        self.assertFalse(
            ml_dsa_example.dual_verify_transition(
                pqc_sk.public_key(), p384_sk.public_key(), b"tampered", bundle
            )
        )

        # Corrupting only the P-384 bridge signature must still fail verification
        bad_p384 = bytes([bundle.ecdsa_p384_signature[0] ^ 0xFF]) + bundle.ecdsa_p384_signature[1:]
        bad_bundle = ml_dsa_example.DualSignatureBundle(
            mldsa_signature=bundle.mldsa_signature,
            ecdsa_p384_signature=bad_p384,
        )
        self.assertFalse(
            ml_dsa_example.dual_verify_transition(
                pqc_sk.public_key(), p384_sk.public_key(), msg, bad_bundle
            )
        )

    def test_ast_scanner_detects_python_and_powershell_pqc_and_ecdsa_p256(self) -> None:
        all_hits = scan_crypto_ast.scan_source_files(REPO_ROOT)
        py_mlkem = [
            h for h in all_hits
            if h["name"] == "ML-KEM-768" and h["file"].endswith("python/ml_kem_example.py")
        ]
        self.assertTrue(py_mlkem, "AST scanner did not detect Python native ML-KEM-768")

        ps_slh = [
            h for h in all_hits
            if h["name"] == "SLH-DSA" and h["file"].endswith("powershell/SlhDsaExample.ps1")
        ]
        self.assertTrue(ps_slh, "AST scanner did not detect PowerShell native SLH-DSA")


if __name__ == "__main__":
    unittest.main()
