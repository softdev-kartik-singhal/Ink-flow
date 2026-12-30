# Phase 0 interview

1. Why specify floor division? Negative operands distinguish rounding rules. Minus seven divided by two floors to minus four.
2. Why record path IDs? Two nodes can print the same value while taking different branches.
3. Why use labels? Edge order can change during serialization. Yes still denotes true.
4. What is precedence? Multiplication binds tighter than addition, so 2 + 3 * 4 gives 14.
5. Why cap intermediate values? A final subtraction could hide an oversized product.

## Whiteboard

Derive the parity path for -4. Floor division gives -2, so the remainder is
-4 minus twice -2, or zero. The test is true. Follow S → A → B → C → E and
expect even. Swapping the destinations yields D and odd.

## Exercise

Write a separate JSON fixture for testing n below zero. Predict the visit
sequences for -1, 0 and 1 before running it.
