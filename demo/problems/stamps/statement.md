# Lonely Stamps

Meera sorts stamps for the college philately club. Every stamp has a colour code $c_i$. A stamp is
*lonely* if no other stamp in the same box has its colour.

You get $t$ boxes. For each box print how many lonely stamps it contains.

## Input
The first line contains $t$. Each box is described by two lines: $n$, then $c_1, \dots, c_n$.

## Output
For each box print one integer on its own line.

## Constraints
- $1 \le t \le 10^4$
- $1 \le n \le 2 \cdot 10^5$
- $1 \le c_i \le 10^6$
- the sum of $n$ over all boxes does not exceed $2 \cdot 10^5$

## Examples
Input
```
2
5
3 1 3 2 7
3
4 4 4
```
Output
```
3
0
```
