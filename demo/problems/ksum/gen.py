import random
import sys

seed, max_n = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)

n = rng.randint(1, max(1, min(max_n, 200000)))
mode = rng.choice(["small", "small", "signed", "huge"])
if mode == "small":
    a = [rng.randint(0, 3) for _ in range(n)]
elif mode == "signed":
    a = [rng.randint(-3, 3) for _ in range(n)]
else:
    a = [rng.choice([-1, 1]) * rng.randint(10**8, 10**9) for _ in range(n)]

# pick k as the sum of a real stretch most of the time, otherwise the answer is almost always 0
if rng.random() < 0.8:
    l = rng.randint(0, n - 1)
    r = rng.randint(l, n - 1)
    k = sum(a[l:r + 1])
else:
    k = rng.randint(-5, 5)
print(n, k)
print(*a)
