"""Synthetic acceptance exercise, not a customer forecast or production model."""
from decimal import Decimal
import os
import unittest


def roll_forward(opening, inflows, outflows):
    if len(inflows) != 13 or len(outflows) != 13:
        raise ValueError("Exactly 13 weeks required")
    values = [opening, *inflows, *outflows]
    if any(type(v) is not int for v in values):
        raise ValueError("Use integer cents, not floats or booleans")
    if any(v < 0 for v in [*inflows, *outflows]):
        raise ValueError("Inflows and outflows must be nonnegative")
    balances = []
    for incoming, outgoing in zip(inflows, outflows):
        opening += incoming - outgoing
        balances.append(opening)
    return balances


def cost_per_success(cost_cents, successful_tasks):
    if type(cost_cents) is not int or cost_cents < 0:
        raise ValueError("Nonnegative integer cents required")
    if type(successful_tasks) is not int or successful_tasks < 0:
        raise ValueError("Nonnegative integer task count required")
    if successful_tasks == 0:
        return None  # undefined, never zero cost per success
    return Decimal(cost_cents) / 100 / successful_tasks


class DiagnosticExercise(unittest.TestCase):
    def test_base_and_independent_total(self):
        closing = roll_forward(1000000, [100000]*13, [120000]*13)
        self.assertEqual(closing, [1000000-20000*w for w in range(1,14)])
        self.assertEqual(closing[-1], 1000000+1300000-1560000)

    def test_delayed_receipts_recover_without_double_count(self):
        incoming = [0, 0, 300000]+[100000]*10
        closing = roll_forward(1000000, incoming, [120000]*13)
        self.assertEqual(sum(incoming), 1300000)
        self.assertEqual(closing[:3], [880000,760000,940000])
        self.assertEqual(min(closing), 740000)
        self.assertEqual(closing[-1], 740000)

    def test_shortfall_is_visible_not_clamped(self):
        self.assertEqual(roll_forward(0,[0]*13,[100]*13)[-1], -1300)

    def test_receipts_beyond_horizon_reduce_terminal_cash(self):
        closing = roll_forward(1000000,[0,0]+[100000]*11,[120000]*13)
        self.assertEqual(closing[-1],540000)

    def test_invalid_forecast_inputs(self):
        for opening, incoming, outgoing in [
            (0,[0]*12,[0]*13), (0,[0]*13,[0]*14),
            (0,[-1]*13,[0]*13), (0,[0]*13,[-1]*13),
            (0,[True]*13,[0]*13), (0.1,[0]*13,[0]*13)]:
            with self.subTest(incoming=incoming, outgoing=outgoing):
                with self.assertRaises(ValueError):
                    roll_forward(opening,incoming,outgoing)

    def test_quality_adjusted_cost(self):
        self.assertEqual(cost_per_success(12000,80), Decimal('1.50'))
        self.assertEqual(cost_per_success(9000,50), Decimal('1.80'))
        self.assertEqual(cost_per_success(9000,50)/cost_per_success(12000,80)-1, Decimal('.20'))
        self.assertIsNone(cost_per_success(100,0))
        for cost, successes in [(-1,1),(100,-1),(True,1),(100,True)]:
            with self.assertRaises(ValueError): cost_per_success(cost,successes)

    def test_savings_overlap_and_timing(self):
        # Both suggestions remove costs from the SAME subscription.
        alternatives = {'cancel':10000, 'switch':6000}
        chosen_monthly = alternatives['cancel']
        self.assertEqual(chosen_monthly*3-3000,27000)
        self.assertNotEqual(chosen_monthly, sum(alternatives.values()))
        # Cancellation effective a month later reduces the horizon benefit.
        self.assertEqual(chosen_monthly*2-3000,17000)

    def test_pooled_cost_uses_success_weights(self):
        # Same task rubric; do not average ratios with unequal denominators.
        pooled = cost_per_success(10000+9000,100+10)
        self.assertEqual(pooled, Decimal(190)/110)
        unweighted = (cost_per_success(10000,100)+cost_per_success(9000,10))/2
        self.assertEqual(unweighted, Decimal('5'))
        self.assertNotEqual(pooled, unweighted)
        self.assertEqual(cost_per_success(10000+9000+2000+3000,110),Decimal(240)/110)

    def test_failed_attempt_and_review_costs_remain_in_numerator(self):
        # 100 final accepted tasks; retries are not additional successes.
        api_cents, retry_cents, review_cents = 10000,2000,3000
        self.assertEqual(cost_per_success(api_cents+retry_cents+review_cents,100),Decimal('1.50'))
        # A zero-success cohort still contributes costs to pooled economics.
        self.assertEqual(cost_per_success(10000+2000,100+0),Decimal('1.20'))


if __name__ == '__main__':
    print(f'SYNTHETIC_EXERCISE subprocess_pid={os.getpid()}; not model inference')
    unittest.main(verbosity=2)
