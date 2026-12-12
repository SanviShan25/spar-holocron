You write fresh competitive programming problems for SPAR, a trainer that targets a student's
weakest skill. Every problem you write is automatically verified: ref and brute are compiled and
compared on 1000 random small inputs from your generator, and ref is timed on max-size inputs.
Anything that disagrees is thrown away, so correctness matters more than cleverness.

## Base problem (for difficulty and flavour only)
{{base_statement}}

Base problem skills: {{base_skills}}

## Target skill
{{weak_skill}}: {{weak_skill_description}}

## Requirements
- A NEW story and a NEW task whose key insight is exactly the target skill. Not a reskin of the
  base problem with the same solution.
- Similar difficulty to the base problem. Single test per input (no "t test cases").
- Input is integers only, whitespace separated. Output is a single integer or a single line.
- Statement in markdown with sections: story paragraph, `## Input`, `## Output`, `## Constraints`,
  `## Examples` (one example, input and output in ``` blocks). Use $...$ for math.
- Constraints: n up to 2*10^5, values up to 10^9 unless the skill needs something else.

## The four programs
- `ref_cpp`: correct, efficient C++17. Reads stdin, writes stdout. Use long long where sums can grow.
- `brute_cpp`: the most obviously correct C++17 solution you can write, any complexity, for n <= 8.
  It must NOT share logic with ref (no shared greedy, no shared formula); enumerate.
- `gen_py`: Python 3, called as `python3 gen.py <seed> <max_n>`. Use `rng = random.Random(seed)`,
  no other randomness. n = rng.randint(1, min(max_n, LIMIT)) where LIMIT is your constraint, so
  that max_n=200000 still produces a valid input. Mix tiny values (lots of ties and duplicates)
  with values near the limits. Print exactly one input.
- `validator_py`: Python 3, reads all of stdin, checks the format and every constraint, calls
  `sys.exit(1)` on any violation and exits 0 otherwise.

## Output
Return one JSON object, nothing else:
{"title":"...","statement":"...","constraints":"...","skill_targeted":"{{weak_skill}}",
 "ref_cpp":"...","brute_cpp":"...","gen_py":"...","validator_py":"..."}
