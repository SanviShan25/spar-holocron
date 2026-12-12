# Exact Change at the Canteen

The canteen till has an unlimited supply of coins of $m$ different values $d_1, \dots, d_m$ (the
values are made up by the canteen owner and are not necessarily a "nice" currency).

Pay exactly $S$ using as few coins as possible. If it cannot be done, print $-1$.

## Input
The first line contains $m$ and $S$. The second line contains $d_1, \dots, d_m$.

## Output
The minimum number of coins, or $-1$.

## Constraints
- $1 \le m \le 100$
- $1 \le S \le 10^5$
- $1 \le d_i \le 10^5$ (values may repeat)

## Examples
Input
```
3 6
1 3 4
```
Output
```
2
```

Input
```
2 7
2 4
```
Output
```
-1
```
