// BUG: accumulates into int, overflows once the sum leaves [-2^31, 2^31)
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    int s = 0;
    for (int i = 0; i < n; i++) {
        int x;
        cin >> x;
        s += x;
    }
    cout << s << "\n";
}
