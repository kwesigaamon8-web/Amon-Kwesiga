// SPDX-License-Identifier: Apache-2.0
const hours48 = 48 * 3600000;

function instant(iso) {
  const ms = Date.parse(iso);
  if (!Number.isFinite(ms) || new Date(ms).toISOString() !== iso) {
    throw new RangeError('Expected an exact UTC timestamp with milliseconds');
  }
  return ms;
}

export function assess({ deposit, returned, held, departure, cancelled }) {
  if (![deposit, returned, held].every(x => Number.isSafeInteger(x) && x >= 0))
    throw new RangeError('Use whole nonnegative UGX');
  if (returned > deposit || held > deposit - returned)
    throw new RangeError('Returned plus held exceeds deposit');
  const remaining = instant(departure) - instant(cancelled);
  const fee = remaining >= hours48 ? 0 : remaining < 0 ? deposit : Math.min(20000, deposit);
  const net = deposit - returned - held - fee;
  return { fee, available: Math.max(0, net), review: net < 0 };
}
