# Phase 1 interview

1. What does reverse reachability prove? Every visited vertex has some directed route to End.
2. Why check cycles separately? A loop can have an exit that the input never selects.
3. What is a topological order? A sequence with every source before its targets. It makes all parent facts available at a merge.
4. How does the parser reject calls? A name consumes one atom. An adjacent opening parenthesis remains an unexpected token.
5. Why copy the environment? Otherwise assigning x again would rewrite history through a shared dictionary.

## Whiteboard

Read n and branch. The left side assigns x, the right assigns y. Can a
shared Print use x? Incoming sets are {n,x} and {n,y}. Their intersection
is {n}. Reject x. Add an assignment to x on the right and the intersection
becomes {n,x}. Computing this in parent-first order needs one pass over a DAG.

## Exercise

Add a test assigning n = n + 1 after Read. Assert that the Read snapshot
still contains the original value and the next snapshot contains its successor.
