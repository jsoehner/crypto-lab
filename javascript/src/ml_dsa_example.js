import { createSign, createVerify, generateKeyPairSync, randomBytes } from 'node:crypto';
import { ml_dsa65 } from '@noble/post-quantum/ml-dsa.js';

export const DEFAULT_CONTEXT = new TextEncoder().encode('crypto-lab:ml-dsa-65:v3');
export const APPROVED_TRANSITIONAL_CURVES = new Set(['secp384r1', 'secp521r1']);

/**
 * Enforce >=384-bit ECC minimum; disallow P-256 (prime256v1/secp256r1) and weaker curves.
 * @param {string} namedCurve
 */
export function assertApprovedEllipticCurve(namedCurve) {
  if (!APPROVED_TRANSITIONAL_CURVES.has(namedCurve)) {
    throw new RangeError(
      `Disallowed elliptic curve '${namedCurve}': curves below 384-bit (including ECDSA P-256 / prime256v1) are disallowed. ` +
        `Use ML-DSA-65 (FIPS 204) or a >=384-bit transitional bridge (secp384r1 / secp521r1).`
    );
  }
}

/**
 * Generate an ML-DSA-65 (NIST FIPS 204) keypair.
 * @returns {{ publicKey: Uint8Array, secretKey: Uint8Array }}
 */
export function generateKeyPair() {
  const seed = randomBytes(32);
  return ml_dsa65.keygen(seed);
}

/**
 * Sign a message using ML-DSA-65 (@noble/post-quantum >= 0.8.0 API).
 * @param {Uint8Array} secretKey
 * @param {Uint8Array} message
 * @param {Uint8Array} [context]
 * @returns {Uint8Array}
 */
export function sign(secretKey, message, context = DEFAULT_CONTEXT) {
  const opts = context ? { context } : undefined;
  return ml_dsa65.sign(message, secretKey, opts);
}

/**
 * Verify an ML-DSA-65 signature (@noble/post-quantum >= 0.8.0 API).
 * @param {Uint8Array} publicKey
 * @param {Uint8Array} message
 * @param {Uint8Array} signature
 * @param {Uint8Array} [context]
 * @returns {boolean}
 */
export function verify(publicKey, message, signature, context = DEFAULT_CONTEXT) {
  const opts = context ? { context } : undefined;
  return ml_dsa65.verify(signature, message, publicKey, opts);
}

/**
 * Generate a >=384-bit ECDSA transitional bridge keypair (P-384 default; P-256 disallowed).
 * @param {string} [namedCurve='secp384r1']
 */
export function generateP384BridgeKeyPair(namedCurve = 'secp384r1') {
  assertApprovedEllipticCurve(namedCurve);
  return generateKeyPairSync('ec', { namedCurve });
}

/**
 * Dual-Sign (ML-DSA-65 + ECDSA-P384) replacing deprecated ECDSA-P256.
 */
export function dualSignTransition(mlDsaSecretKey, p384PrivateKey, message, context = DEFAULT_CONTEXT) {
  const mldsaSignature = sign(mlDsaSecretKey, message, context);
  const signer = createSign('SHA384');
  signer.update(message);
  signer.end();
  const ecdsaP384Signature = signer.sign(p384PrivateKey);
  return { mldsaSignature, ecdsaP384Signature };
}

/**
 * Verify both ML-DSA-65 and ECDSA-P384 signatures in a dual-signed bundle.
 */
export function dualVerifyTransition(mlDsaPublicKey, p384PublicKey, message, bundle, context = DEFAULT_CONTEXT) {
  if (!verify(mlDsaPublicKey, message, bundle.mldsaSignature, context)) {
    return false;
  }
  const verifier = createVerify('SHA384');
  verifier.update(message);
  verifier.end();
  return verifier.verify(p384PublicKey, bundle.ecdsaP384Signature);
}
