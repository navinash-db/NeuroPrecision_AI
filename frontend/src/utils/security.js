import CryptoJS from 'crypto-js';

// --- SECURITY CONFIGURATION ---
// This MUST match the key used in api.py
const SECURITY_SECRET_KEY = 'NEURO_PRECISION_SEC_KEY_2026_PRI';

/**
 * Decrypts an AES-256 encrypted payload from the backend.
 * @param {Object} responseData - The JSON response from the API.
 * @returns {Object} - The decrypted JSON data.
 */
export const decryptPayload = (responseData) => {
  // If the payload is not locked, return as is
  if (!responseData || !responseData.locked || !responseData.payload) {
    return responseData;
  }

  try {
    const combined = CryptoJS.enc.Base64.parse(responseData.payload);
    
    // Extract IV (first 16 bytes) and Ciphertext
    const iv = CryptoJS.lib.WordArray.create(combined.words.slice(0, 4), 16);
    const ciphertext = CryptoJS.lib.WordArray.create(combined.words.slice(4), combined.sigBytes - 16);
    
    // Convert secret key to WordArray
    const key = CryptoJS.enc.Utf8.parse(SECURITY_SECRET_KEY);
    
    // Decrypt
    const decrypted = CryptoJS.AES.decrypt(
      { ciphertext: ciphertext },
      key,
      {
        iv: iv,
        mode: CryptoJS.mode.CBC,
        padding: CryptoJS.pad.Pkcs7
      }
    );
    
    const decryptedStr = decrypted.toString(CryptoJS.enc.Utf8);
    return JSON.parse(decryptedStr);
  } catch (error) {
    console.error('Decryption failed. Data might be corrupted or key mismatch.', error);
    return responseData;
  }
};
