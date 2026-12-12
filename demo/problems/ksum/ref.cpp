#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long k;
    cin >> n >> k;
    vector<long long> pre(n + 1, 0);
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        pre[i] = pre[i - 1] + x;
    }
    // std::map, not unordered_map: no anti-hash tests to worry about, n log n is plenty
    map<long long, long long> seen;
    long long ans = 0;
    for (int i = 0; i <= n; i++) {
        auto it = seen.find(pre[i] - k);
        if (it != seen.end()) ans += it->second;
        seen[pre[i]]++;
    }
    cout << ans << "\n";
}
