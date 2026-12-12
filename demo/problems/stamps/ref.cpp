#include <bits/stdc++.h>
using namespace std;

int cnt[1000001];

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int t;
    cin >> t;
    while (t--) {
        int n;
        cin >> n;
        vector<int> c(n);
        for (auto &x : c) {
            cin >> x;
            cnt[x]++;
        }
        int lonely = 0;
        for (int x : c) lonely += cnt[x] == 1;
        // undo only what we touched, O(n) instead of O(1e6) per box
        for (int x : c) cnt[x] = 0;
        cout << lonely << "\n";
    }
}
