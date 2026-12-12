import sys


def main():
    try:
        nums = list(map(int, sys.stdin.read().split()))
    except ValueError:
        sys.exit(1)
    if not nums:
        sys.exit(1)
    t, pos, total = nums[0], 1, 0
    if not 1 <= t <= 10**4:
        sys.exit(1)
    for _ in range(t):
        if pos >= len(nums):
            sys.exit(1)
        n = nums[pos]
        pos += 1
        if not 1 <= n <= 2 * 10**5 or pos + n > len(nums):
            sys.exit(1)
        if any(not 1 <= c <= 10**6 for c in nums[pos:pos + n]):
            sys.exit(1)
        pos += n
        total += n
    if pos != len(nums) or total > 2 * 10**5:
        sys.exit(1)


main()
