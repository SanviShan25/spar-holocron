import sys


def main():
    try:
        nums = list(map(int, sys.stdin.read().split()))
    except ValueError:
        sys.exit(1)
    if len(nums) < 2:
        sys.exit(1)
    n, k = nums[0], nums[1]
    if not 1 <= n <= 2 * 10**5 or len(nums) != n + 2:
        sys.exit(1)
    if not -10**14 <= k <= 10**14:
        sys.exit(1)
    if any(not -10**9 <= x <= 10**9 for x in nums[2:]):
        sys.exit(1)


main()
