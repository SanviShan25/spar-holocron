#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    if (n < 2) {
        cout << -1 << "\n";
        return 0;
    }
    sort(a.begin(), a.end());
    long long best = LLONG_MAX;
    for (int i = 0; i + 1 < n; i++) best = min(best, a[i + 1] - a[i]);
    cout << best << "\n";
}
