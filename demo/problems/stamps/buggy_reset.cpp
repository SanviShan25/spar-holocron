// BUG: cnt[] is global and never cleared, so colours leak from one box into the next
#include <bits/stdc++.h>
using namespace std;

int cnt[1000001];

int main() {
    int t;
    scanf("%d", &t);
    while (t--) {
        int n;
        scanf("%d", &n);
        vector<int> c(n);
        for (int i = 0; i < n; i++) {
            scanf("%d", &c[i]);
            cnt[c[i]]++;
        }
        int lonely = 0;
        for (int i = 0; i < n; i++)
            if (cnt[c[i]] == 1) lonely++;
        printf("%d\n", lonely);
    }
}
