// BUG: sliding window only works when every a[i] >= 0; refunds (negatives) break it
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    long long k;
    cin >> n >> k;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    long long ans = 0, sum = 0;
    int l = 0;
    for (int r = 0; r < n; r++) {
        sum += a[r];
        while (l < r && sum > k) {
            sum -= a[l];
            l++;
        }
        if (sum == k) {
            ans++;
            int j = l;
            long long t = sum;
            while (j < r && t - a[j] == k) {
                t -= a[j];
                j++;
                ans++;
            }
        }
    }
    cout << ans << "\n";
}
