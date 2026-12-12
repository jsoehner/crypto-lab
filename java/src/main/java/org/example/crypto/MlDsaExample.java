package org.example.crypto;

import java.nio.charset.StandardCharsets;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.Signature;
import java.security.spec.ECGenParameterSpec;
import java.security.spec.NamedParameterSpec;
import java.util.Set;

/**
 * Post-Quantum Digital Signatures using NIST FIPS 204 (ML-DSA-65) and
 * Dual-Signing transition (ML-DSA-65 + ECDSA-P384) replacing deprecated ECDSA-P256.
 * Requires Java 24+ (JEP 497) standard JCA provider.
 */
public final class MlDsaExample {
    public static final Set<String> APPROVED_TRANSITIONAL_CURVES = Set.of("secp384r1", "secp521r1");

    public record DualSignatureBundle(byte[] mlDsaSignature, byte[] ecdsaP384Signature) {}

    private MlDsaExample() {}

    /**
     * Enforce >=384-bit ECC minimum; disallow P-256 (secp256r1) and weaker elliptic curves.
     */
    public static void assertApprovedEllipticCurve(String curveName) {
        if (curveName == null || !APPROVED_TRANSITIONAL_CURVES.contains(curveName.toLowerCase())) {
            throw new IllegalArgumentException(
                    "Disallowed elliptic curve '" + curveName + "': curves below 384-bit "
                            + "(including ECDSA P-256 / secp256r1) are disallowed. "
                            + "Use ML-DSA-65 (FIPS 204) or a >=384-bit transitional bridge (secp384r1 / secp521r1)."
            );
        }
    }

    public static KeyPair generateKeyPair() throws Exception {
        KeyPairGenerator kpg = KeyPairGenerator.getInstance("ML-DSA");
        kpg.initialize(NamedParameterSpec.ML_DSA_65);
        return kpg.generateKeyPair();
    }

    public static KeyPair generateP384BridgeKeyPair(String curveName) throws Exception {
        assertApprovedEllipticCurve(curveName);
        KeyPairGenerator kpg = KeyPairGenerator.getInstance("EC");
        kpg.initialize(new ECGenParameterSpec(curveName));
        return kpg.generateKeyPair();
    }

    public static byte[] sign(PrivateKey privateKey, byte[] message) throws Exception {
        Signature signature = Signature.getInstance("ML-DSA");
        signature.initSign(privateKey);
        signature.update(message);
        return signature.sign();
    }

    public static boolean verify(PublicKey publicKey, byte[] message, byte[] signatureBytes) throws Exception {
        Signature signature = Signature.getInstance("ML-DSA");
        signature.initVerify(publicKey);
        signature.update(message);
        return signature.verify(signatureBytes);
    }

    public static DualSignatureBundle dualSignTransition(
            PrivateKey mlDsaPrivate, PrivateKey p384Private, byte[] message
    ) throws Exception {
        byte[] mlDsaSig = sign(mlDsaPrivate, message);
        Signature ecSig = Signature.getInstance("SHA384withECDSA");
        ecSig.initSign(p384Private);
        ecSig.update(message);
        return new DualSignatureBundle(mlDsaSig, ecSig.sign());
    }

    public static boolean dualVerifyTransition(
            PublicKey mlDsaPublic, PublicKey p384Public, byte[] message, DualSignatureBundle bundle
    ) throws Exception {
        if (!verify(mlDsaPublic, message, bundle.mlDsaSignature())) {
            return false;
        }
        Signature ecSig = Signature.getInstance("SHA384withECDSA");
        ecSig.initVerify(p384Public);
        ecSig.update(message);
        return ecSig.verify(bundle.ecdsaP384Signature());
    }

    public static void main(String[] args) throws Exception {
        KeyPair keys = generateKeyPair();
        byte[] message = "post-quantum signed message".getBytes(StandardCharsets.UTF_8);
        byte[] signature = sign(keys.getPrivate(), message);
        CryptoSupport.require(verify(keys.getPublic(), message, signature), "ML-DSA-65 verification failed");

        KeyPair p384Keys = generateP384BridgeKeyPair("secp384r1");
        DualSignatureBundle bundle = dualSignTransition(keys.getPrivate(), p384Keys.getPrivate(), message);
        CryptoSupport.require(
                dualVerifyTransition(keys.getPublic(), p384Keys.getPublic(), message, bundle),
                "Dual-Sign ML-DSA-65 + ECDSA-P384 verification failed"
        );
        System.out.println("MlDsaExample signatureBytes=" + signature.length + " p384SigBytes=" + bundle.ecdsaP384Signature().length);
    }
}
