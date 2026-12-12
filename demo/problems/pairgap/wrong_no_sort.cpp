// BUG: compares neighbours in input order; only valid if the array is already sorted
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    if (n == 1) {
        cout << -1 << "\n";
        return 0;
    }
    long long best = LLONG_MAX;
    for (int i = 0; i + 1 < n; i++) {
        best = min(best, llabs(a[i + 1] - a[i]));
    }
    cout << best << "\n";
}
