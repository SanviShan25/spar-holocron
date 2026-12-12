import sys


def main():
    tokens = sys.stdin.read().split()
    try:
        nums = list(map(int, tokens))
    except ValueError:
        sys.exit(1)
    if not nums:
        sys.exit(1)
    n = nums[0]
    if not 1 <= n <= 2 * 10**5 or len(nums) != n + 1:
        sys.exit(1)
    if any(not -10**9 <= x <= 10**9 for x in nums[1:]):
        sys.exit(1)


main()
