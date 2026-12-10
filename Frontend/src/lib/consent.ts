/**
 * Consent shown before the first analysis. When the text changes in substance,
 * update `CONSENT_VERSION` here and in `Backend/app/core/consent.py`.
 */
export const CONSENT_VERSION = "2026-12-10";

export const CONSENT_STATEMENT =
  "I am 18 or older and I agree that my two body photos, height and weight are processed on the server to estimate my measurements.";

export const CONSENT_DETAILS: readonly string[] = [
  "Photos are used only for the calculation and are not saved or used to train models.",
  "Height, weight and the estimated measurements are saved until you delete your account.",
  "You can withdraw this consent on your profile page at any time.",
];
