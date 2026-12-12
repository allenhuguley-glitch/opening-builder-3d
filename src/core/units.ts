export const IN = 0.0254;
export const inch = (v: number) => v * IN;
export const toInch = (m: number) => m / IN;

/** Format inches as architectural fraction to nearest 1/64. */
export function fmtIn(v: number): string {
  const neg = v < 0; v = Math.abs(v);
  let whole = Math.floor(v);
  let num = Math.round((v - whole) * 64);
  if (num === 64) { whole++; num = 0; }
  let den = 64;
  while (num && num % 2 === 0) { num /= 2; den /= 2; }
  const s = num ? (whole ? `${whole}-${num}/${den}` : `${num}/${den}`) : `${whole}`;
  return (neg ? '-' : '') + s + '"';
}
export const fmtMm = (inches: number) => `${(inches * 25.4).toFixed(1)} mm`;

export const getN = (p: Record<string, unknown>, k: string) => Number(p[k]);
