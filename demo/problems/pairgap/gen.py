import random
import sys

seed, max_n = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)

n = rng.randint(1, max(1, min(max_n, 200000)))
# small ranges make duplicates (answer 0) likely, huge ranges make the int difference overflow
lo, hi = rng.choice([(1, 10), (-50, 50), (-10**9, 10**9), (-10**9, 10**9)])
a = [rng.randint(lo, hi) for _ in range(n)]
if n == 2 and rng.random() < 0.3:
    a[0], a[1] = -10**9, 10**9
print(n)
print(*a)
