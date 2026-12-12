# Ledger Stretches

A shop keeps a ledger of $n$ daily balance changes $a_1, \dots, a_n$. Deposits are positive,
refunds are negative. The auditor wants to know how many *stretches* of consecutive days add up to
exactly $k$.

Count the pairs $(l, r)$ with $1 \le l \le r \le n$ such that $a_l + a_{l+1} + \dots + a_r = k$.

## Input
The first line contains $n$ and $k$. The second line contains $a_1, \dots, a_n$.

## Output
One integer: the number of stretches with sum exactly $k$.

## Constraints
- $1 \le n \le 2 \cdot 10^5$
- $-10^9 \le a_i \le 10^9$
- $-10^{14} \le k \le 10^{14}$

## Examples
Input
```
5 3
1 2 0 3 -3
```
Output
```
5
```

The five stretches are $[1,2]$, $[1,3]$, $[1,5]$, $[3,4]$ and $[4,4]$.
