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
            bool alone = true;
            for (int j = 0; j < n; j++)
                if (i != j && c[i] == c[j]) alone = false;
            lonely += alone;
        }
        cout << lonely << "\n";
    }
}
