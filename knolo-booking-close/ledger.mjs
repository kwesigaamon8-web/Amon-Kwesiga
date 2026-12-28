// One snapshot, one booking and one currency. No I/O or payment actions.
const text = x => typeof x === 'string' && x.length > 0 && x.trim() === x;
const units = x => Number.isSafeInteger(x) && x >= 0;
const review = (reason, rows = []) => ({state: 'review', reason, rows});

export function closeBooking(input) {
  if (!input || typeof input !== 'object') return review('missing booking');
  const {id, currency, price, reduction = 0, events} = input;
  if (!text(id) || !text(currency) || !/^[A-Z]{3}$/.test(currency) ||
      !units(price) || !units(reduction) || reduction > price || !Array.isArray(events)) {
    return review('invalid booking terms');
  }
  const seen = new Map();
  const duplicateRows = [], pendingRows = [];
  const totals = {settled: {payment: 0, refund: 0}, pending: {payment: 0, refund: 0}};
  for (const [index, e] of events.entries()) {
    const row = index + 1;
    if (!e || !text(e.provider) || !text(e.ref)) return review('missing or padded reference', [row]);
    if (e.booking !== id || e.currency !== currency) return review('foreign booking or currency', [row]);
    if (!['payment','refund'].includes(e.kind) || !['pending','settled'].includes(e.status) ||
        !units(e.amount) || !e.amount) return review('invalid event', [row]);
    const key = JSON.stringify([e.provider, e.ref]);
    const fields = JSON.stringify([e.kind, e.status, e.amount]);
    const first = seen.get(key);
    if (first) {
      if (first.fields !== fields) return review('conflicting reference', [first.row, row]);
      duplicateRows.push(row);
      continue;
    }
    seen.set(key, {fields, row});
    if (e.status === 'pending') pendingRows.push(row);
    const value = totals[e.status][e.kind] + e.amount;
    if (!units(value)) return review('total exceeds exact integer range');
    totals[e.status][e.kind] = value;
  }
  const {payment: received, refund: refunded} = totals.settled;
  if (refunded > received) return review('refund exceeds settled payments');
  const retained = received - refunded;
  const revisedPrice = price - reduction;
  const gap = revisedPrice - retained;
  const state = pendingRows.length ? 'hold' : gap > 0 ? 'shortfall' : gap < 0 ? 'surplus' : 'balanced';
  return {state, currency, received, refunded, retained, revisedPrice, gap, duplicateRows, pendingRows,
    pending: totals.pending};
}
