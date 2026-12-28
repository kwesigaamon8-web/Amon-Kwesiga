# Duplicate references in a daily booking export

When two rows appear to show the same transfer, start with one booking, one currency and integer minor units. Use the provider and its event reference together as the key. A second identical settled event from the same provider is a copy. Count it once and report its row number. Two different references for equal amounts are two payments. Never merge by amount, date or guest name alone. A changed value under an existing reference requires review before any total can be trusted.

Fictional case Palm 17. A 4000-cent deposit and a 6000-cent balance arrived. The balance row was copied. The two unique receipts total 10000 cents. The matching rule is independent of input order.
