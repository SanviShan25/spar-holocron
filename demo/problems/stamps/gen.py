import random
import sys

seed, max_n = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)

budget = max(1, min(max_n, 200000))
t = rng.randint(1, min(budget, 6 if budget <= 20 else 10**4))
# split the n budget between boxes, every box gets at least one stamp
sizes = [1] * t
for _ in range(rng.randint(0, budget - t) if budget > t else 0):
    sizes[rng.randrange(t)] += 1
colours = rng.choice([3, 5, 10**6])
print(t)
for n in sizes:
    print(n)
    print(*(rng.randint(1, colours) for _ in range(n)))
