// BUG: prefix sums and k stored in int, they overflow as soon as values are ~1e9
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    map<int, int> cnt;
    cnt[0] = 1;
    int pre = 0;
    long long ans = 0;
    for (int i = 0; i < n; i++) {
        int x;
        cin >> x;
        pre += x;
        if (cnt.count(pre - k)) ans += cnt[pre - k];
        cnt[pre]++;
    }
    cout << ans << "\n";
}
