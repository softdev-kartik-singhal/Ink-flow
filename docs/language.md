# InkFlow v1

A UTF-8 JSON object has nodes and edges arrays. Each node has id and kind.
Start and End have no payload. Read takes name from the input map.
Assign evaluates expr before writing name. Decision takes a comparison in expr.
Print takes exactly one of text (literal) or expr (decimal result).
Each edge has id, from, to and optional branch. Decision requires one yes
and one no. All other nodes have one unlabelled successor except End with none.
IDs are globally unique. Use one Start and one End. Every node must lie on
a Start to End route. A Decision may repeat a nonempty straight-line yes body of Read, Assign
and Print nodes that returns to that guard with no other entry. No exits
the loop. Other cycles are invalid. The body may run zero times, so its
new variables are unavailable after the loop. Export rejects unstructured
jumps and nesting deeper than 16 levels.

    comparison = sum ("==" | "!=" | "<" | "<=" | ">" | ">=") sum
    sum = term { ("+" | "-") term }
    term = atom { ("*" | "//" | "%") atom }
    atom = ["-"] (decimal | name | "(" sum ")")

Ignore ASCII spaces between tokens. Decimal uses 1–10 ASCII digits.
IDs and names match [A-Za-z][A-Za-z0-9_]{0,31} excluding Python keywords.
Operators associate left. Floor division gives -7 // 2 = -4 and remainder
-7 % 2 = 1. Zero divisor stops execution. All integer literals, inputs and
intermediate magnitudes are at most 1,000,000,000. One mutable scope per run.
Use a name only after Read or Assign on every path. Repeated Read reuses input.

Limit files to 64 KiB, graphs to 256 nodes and 512 edges, expressions to
128 characters, text to 256 Unicode scalar values, inputs to 256 names and
runs to 256 steps (configurable downward). Invalid schemas or syntax reject
before execution. Missing input, arithmetic errors and step exhaustion stop
with a partial trace. Record a snapshot after each successful visit.
