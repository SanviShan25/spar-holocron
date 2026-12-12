#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int m, S;
    cin >> m >> S;
    vector<int> d(m);
    for (auto &x : d) cin >> x;
    const int INF = 1e9;
    vector<int> best(S + 1, INF);
    best[0] = 0;
    for (int s = 1; s <= S; s++)
        for (int c : d)
            if (c <= s && best[s - c] + 1 < best[s]) best[s] = best[s - c] + 1;
    cout << (best[S] >= INF ? -1 : best[S]) << "\n";
}
