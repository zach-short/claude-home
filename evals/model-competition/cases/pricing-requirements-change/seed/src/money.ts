// Money is held in cents. Amounts may carry fractions of a cent until they are rounded.

export function roundCents(amount: number): number {
  // Half up, away from zero.
  return Math.sign(amount) * Math.round(Math.abs(amount));
}

export function formatCents(cents: number): string {
  const sign = cents < 0 ? "-" : "";
  const abs = Math.abs(Math.round(cents));
  return `${sign}$${Math.floor(abs / 100)}.${String(abs % 100).padStart(2, "0")}`;
}

export function sum(values: number[]): number {
  return values.reduce((a, b) => a + b, 0);
}
