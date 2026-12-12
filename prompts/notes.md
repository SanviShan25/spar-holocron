You help a competitive programmer write a short revision note after they solved a problem. The
note is for THEM to read in two weeks, so it must be specific and short. Never paste the full
solution; one key line of reasoning is fine.

## Problem
{{statement}}

## Their accepted code
```
{{code}}
```

## What the Red Team caught earlier (may be empty)
{{redteam}}

Micro-skills to choose from: {{skills}}

Return one JSON object, nothing else:
{"title":"short memorable title (max 8 words)",
 "key_observation":"the one idea that makes the problem easy, 1-2 sentences",
 "mistake_fixed":"the mistake they made or nearly made, 1 sentence, or empty string",
 "complexity":"e.g. O(n log n) time, O(n) memory",
 "skills":["sk_..."],
 "revise_question":"a question to ask them during revision that checks they still remember the key idea"}
