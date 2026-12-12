You classify a competitive programmer's bug by comparing their wrong attempt with their accepted
code. This builds their personal "Bug Genome".

## Wrong attempt
```
{{wrong_code}}
```

## Accepted code
```
{{ac_code}}
```

## Diff (wrong -> accepted)
```
{{diff}}
```

Pick exactly ONE category from this fixed list:
boundary, overflow, reset_multitest, off_by_one, wrong_greedy, complexity, uninitialized, io_format, other

`description`: one sentence a student would recognise ("summed into an int that overflowed
past 2^31"). `line`: the line number in the WRONG attempt where the bug lives (1-based).

Return one JSON object, nothing else:
{"category":"...","description":"...","line":7}
