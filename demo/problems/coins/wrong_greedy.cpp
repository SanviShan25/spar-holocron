// BUG: largest-coin-first greedy; fails on {1,3,4} with S=6 and on cases where it gets stuck
#include <bits/stdc++.h>
using namespace std;

int main() {
    int m, S;
    cin >> m >> S;
    vector<int> d(m);
    for (int i = 0; i < m; i++) cin >> d[i];
    sort(d.rbegin(), d.rend());
    int coins = 0;
    for (int i = 0; i < m; i++) {
        coins += S / d[i];
        S %= d[i];
    }
    if (S != 0) cout << -1 << endl;
    else cout << coins << endl;
}
