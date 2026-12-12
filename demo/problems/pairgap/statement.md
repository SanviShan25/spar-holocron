# Quiet Neighbours

The houses on Lantern Street have house numbers $a_1, a_2, \dots, a_n$ (they are not in order, and
some numbers can repeat or be negative, the street is old). Two houses are *quiet neighbours* if the
difference of their numbers is as small as possible.

Print the smallest value of $|a_i - a_j|$ over all pairs $i < j$. If there is no pair at all, print $-1$.

## Input
The first line contains $n$. The second line contains $a_1, \dots, a_n$.

## Output
One integer: the smallest difference, or $-1$ if $n = 1$.

## Constraints
- $1 \le n \le 2 \cdot 10^5$
- $-10^9 \le a_i \le 10^9$

## Examples
Input
```
5
10 3 17 5 11
```
Output
```
1
```

Input
```
1
42
```
Output
```
-1
```
