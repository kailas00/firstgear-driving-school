const inrFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
});

/**
 * Format integer paise as an INR string, e.g. 350000 -> "₹3,500.00".
 * Money from the API is always integer paise; divide by 100 only for display.
 */
export function formatPaise(paise: number): string {
  return inrFormatter.format(paise / 100);
}
