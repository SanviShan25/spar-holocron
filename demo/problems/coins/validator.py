import sys


def main():
    try:
        nums = list(map(int, sys.stdin.read().split()))
    except ValueError:
        sys.exit(1)
    if len(nums) < 2:
        sys.exit(1)
    m, s = nums[0], nums[1]
    if not 1 <= m <= 100 or not 1 <= s <= 10**5 or len(nums) != m + 2:
        sys.exit(1)
    if any(not 1 <= x <= 10**5 for x in nums[2:]):
        sys.exit(1)


main()
