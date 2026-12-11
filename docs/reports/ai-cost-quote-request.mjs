// No personal data, wallet access, network calls or automatic submission.
export function quoteRequest(input) {
  if (!input || typeof input !== "object") throw new TypeError("Input required");
  const choices = ["public-source benchmark brief","tailored API spend review"];
  if (!choices.includes(input.service)) throw new RangeError("Select an offered service");
  const deadlines = ["1–3 business days","4–7 business days","Flexible"];
  if (!deadlines.includes(input.deadline)) throw new RangeError("Select a deadline");
  const fees = [15,50];
  return [
    "ENIGMA AI cost intelligence — request for quotation",
    "Service: "+input.service,
    "Indicative budget: USD "+fees[choices.indexOf(input.service)]+" equivalent in native BTC mainnet (subject to agreement).",
    "Preferred delivery window: "+input.deadline+"; confirm availability first.",
    "Acceptance: dated official sources, stated assumptions, sensitivity analysis, and a reproducible calculation.",
    "No confidential billing records, customer data, keys, or wallet signatures in this public request.",
    "Please confirm scope, final fee, delivery, acceptance and the exact Bitcoin mainnet payment route before work or payment."
  ].join("\n");
}
