/** Text color of an account balance: positive green, negative red, zero neutral. */
export function balanceClass(value: number): string {
  if (value > 0) return "text-success";
  if (value < 0) return "text-danger";
  return "text-light";
}
