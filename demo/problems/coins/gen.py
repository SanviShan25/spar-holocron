import random
import sys

seed, max_n = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)

big = max_n > 1000
m = rng.randint(1, max(1, min(max_n, 100)))
top = 10**5 if big else rng.choice([5, 10, 25])
S = rng.randint(1, 10**5 if big else max(1, max_n * 4))
d = [rng.randint(1, top) for _ in range(m)]
# coin sets like {1, 3, 4} are where "take the biggest coin" falls apart
if m >= 3 and rng.random() < 0.3:
    d[:3] = [1, 3, 4]
print(m, S)
print(*d)
