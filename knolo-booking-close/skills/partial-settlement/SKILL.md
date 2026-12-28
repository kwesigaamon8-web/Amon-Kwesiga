# Separate pending from settled funds

Check for a pending deposit or balance before closing a booking. Include only settled rows in retained cash. List pending rows separately. If a pending record and settled record disagree under one key, require the final provider export. Do not guess the latest state from row order.

Fictional case Bay 22. A 3000-cent deposit settled and 7000 cents are pending on a 10000-cent reservation. The settled shortfall is 7000. Hold for review and check the next statement before acting. Never label a pending amount as an additional payment due.
