export const GSTIN_CHARSET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
export const GSTIN_REGEX = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z][A-Z0-9][0-9A-Z]$/;

export function computeGstinChecksum(first14: string): string {
  let sum = 0;
  for (let i = 0; i < 14; i++) {
    const val = GSTIN_CHARSET.indexOf(first14[i].toUpperCase());
    if (val < 0) return "";
    const mult = i % 2 === 0 ? 1 : 2;
    const prod = val * mult;
    sum += Math.floor(prod / 36) + (prod % 36);
  }
  const idx = (36 - (sum % 36)) % 36;
  return GSTIN_CHARSET[idx];
}

export function previewValidateGstin(raw: string): { formatValid: boolean; checksumValid: boolean; expected?: string } {
  const clean = raw.toUpperCase().replace(/\s+/g, "");
  if (clean.length !== 15 || !GSTIN_REGEX.test(clean)) {
    return { formatValid: false, checksumValid: false };
  }
  const expected = computeGstinChecksum(clean.slice(0, 14));
  return { formatValid: true, checksumValid: clean[14] === expected, expected };
}

export const INDIAN_STATES = [
  "Andhra Pradesh",
  "Arunachal Pradesh",
  "Assam",
  "Bihar",
  "Chhattisgarh",
  "Delhi",
  "Goa",
  "Gujarat",
  "Haryana",
  "Himachal Pradesh",
  "Jammu and Kashmir",
  "Jharkhand",
  "Karnataka",
  "Kerala",
  "Ladakh",
  "Madhya Pradesh",
  "Maharashtra",
  "Manipur",
  "Meghalaya",
  "Mizoram",
  "Nagaland",
  "Odisha",
  "Puducherry",
  "Punjab",
  "Rajasthan",
  "Sikkim",
  "Tamil Nadu",
  "Telangana",
  "Tripura",
  "Uttar Pradesh",
  "Uttarakhand",
  "West Bengal",
  "Chandigarh",
];
