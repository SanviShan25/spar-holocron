// BUG: counts each colour with std::count over the whole box, O(n^2) on one box of 2e5
#include <bits/stdc++.h>
using namespace std;

int main() {
    int t;
    cin >> t;
    while (t--) {
        int n;
        cin >> n;
        vector<int> c(n);
        for (auto &x : c) cin >> x;
        int lonely = 0;
        for (int i = 0; i < n; i++) {
            if (count(c.begin(), c.end(), c[i]) == 1) lonely++;
        }
        cout << lonely << "\n";
    }
}
