#include <bits/stdc++.h>
using namespace std;

// deliberately dumb: store everything, then add up with __int128 so overflow can't happen
int main() {
    int n;
    cin >> n;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;
    __int128 s = 0;
    for (auto x : a) s += x;
    cout << (long long)s << "\n";
}
