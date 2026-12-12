#include <bits/stdc++.h>
using namespace std;

// BFS over "amount paid so far": the first time we reach S is the fewest coins
int main() {
    int m, S;
    cin >> m >> S;
    vector<int> d(m);
    for (auto &x : d) cin >> x;
    vector<int> dist(S + 1, -1);
    queue<int> q;
    dist[0] = 0;
    q.push(0);
    while (!q.empty()) {
        int v = q.front();
        q.pop();
        for (int c : d) {
            int u = v + c;
            if (u <= S && dist[u] == -1) {
                dist[u] = dist[v] + 1;
                q.push(u);
            }
        }
    }
    cout << dist[S] << "\n";
}
