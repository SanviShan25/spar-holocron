#include <bits/stdc++.h>
using namespace std;

// every pair, no sorting tricks
int main() {
    int n;
    cin >> n;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    long long best = -1;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++) {
            long long d = llabs(a[i] - a[j]);
            if (best == -1 || d < best) best = d;
        }
    cout << best << "\n";
}
