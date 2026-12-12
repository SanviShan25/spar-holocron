import random
import sys

seed, max_n = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)

n = rng.randint(1, max(1, max_n))
# mix small and huge values, otherwise random tests almost never overflow an int
hi = rng.choice([10, 1000, 10**9, 10**9])
a = [rng.randint(-hi, hi) for _ in range(n)]
print(n)
print(*a)
