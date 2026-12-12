import { randomBytes } from 'node:crypto';
import { slh_dsa_sha2_128f } from '@noble/post-quantum/slh-dsa.js';

export const DEFAULT_CONTEXT = new TextEncoder().encode('crypto-lab:slh-dsa:v3');

/**
 * Generate an SLH-DSA-SHA2-128f (NIST FIPS 205 / SPHINCS+) stateless hash-based keypair.
 * Ideal for high-assurance root/CA and firmware signatures with zero lattice assumptions.
 * @returns {{ publicKey: Uint8Array, secretKey: Uint8Array }}
 */
export function generateKeyPair() {
  const seed = randomBytes(48);
  return slh_dsa_sha2_128f.keygen(seed);
}

/**
 * Sign a message with SLH-DSA (FIPS 205, @noble/post-quantum >= 0.8.0 API).
 * @param {Uint8Array} secretKey
 * @param {Uint8Array} message
 * @param {Uint8Array} [context]
 * @returns {Uint8Array}
 */
export function sign(secretKey, message, context = DEFAULT_CONTEXT) {
  const opts = context ? { context } : undefined;
  return slh_dsa_sha2_128f.sign(message, secretKey, opts);
}

/**
 * Verify an SLH-DSA (FIPS 205, @noble/post-quantum >= 0.8.0 API) signature.
 * @param {Uint8Array} publicKey
 * @param {Uint8Array} message
 * @param {Uint8Array} signature
 * @param {Uint8Array} [context]
 * @returns {boolean}
 */
export function verify(publicKey, message, signature, context = DEFAULT_CONTEXT) {
  const opts = context ? { context } : undefined;
  return slh_dsa_sha2_128f.verify(signature, message, publicKey, opts);
}
