// Independent kernel for these two specific formats. Column numbers are zero based.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <numeric>
#include <vector>
using namespace std;
struct Rules {
    int teams, rb, wr, te, flex, stride;
};
constexpr Rules original{12, 2, 2, 1, -1, 10};
using Roster = vector<int>;
struct Score {
    double act = 0, best = 0;
};
// Eligibility is nested: dedicated, then regular flex, then SF.
// Insert a column last for a target. Equal projections prefer earlier columns.
static double start(const Roster &ids, int remove, int add, bool sf, const int *pos,
                    const double *rank, const double *pts, int *chosen, const Rules &rules) {
    int left[] = {1, rules.rb, rules.wr, rules.te}, n = 0;
    int regular = rules.flex < 0 ? (sf ? 3 : 2) : rules.flex;
    int top[4][16] = {}, len[4] = {};
    auto consider = [&](int i) {
        if (i < 0 || rank[i] <= 0)
            return;
        int p = pos[i], j = len[p], cap = left[p] + (p == 0 ? int(sf) : (regular + int(sf)));
        if (j == cap && rank[top[p][j - 1]] >= rank[i])
            return;
        while (j && rank[top[p][j - 1]] < rank[i]) {
            top[p][j] = top[p][j - 1];
            --j;
        }
        top[p][j] = i;
        if (len[p] < cap)
            ++len[p];
    };
    for (int i : ids)
        if (i != remove)
            consider(i);
    consider(add);
    double subtotal[4] = {};
    auto take = [&](int i) {
        subtotal[pos[i]] += pts[i];
        if (chosen)
            chosen[n++] = i;
    };
    for (int p = 0; p < 4; p++)
        for (int j = 0; j < min(len[p], left[p]); j++)
            take(top[p][j]);
    for (int f = 0; f < (regular + int(sf)); ++f) {
        int best = -1;
        for (int p = 3; p >= int(!(sf && f == regular)); --p) {
            if (left[p] < len[p] &&
                (best < 0 || rank[top[p][left[p]]] > rank[top[best][left[best]]]))
                best = p;
        }
        if (best >= 0)
            take(top[best][left[best]++]);
    }
    return subtotal[0] + subtotal[1] + subtotal[2] + subtotal[3];
}

// A and B share the donor replacement. On historical rosters the donor
// can change weekly. When the target owns the player B is the original.
extern "C" void lineups_format(int W, int N, int sf, int B, const int *pos, const double *pre,
                        const double *pts, const double *exp, const int *owner, const int *waiver,
                        const int *player, const int *target, int *started, double *act, double *mx,
                        double *A, double *Z, double *dm, int unique, const Rules *format) {
    const int teams = format->teams, stride = format->stride;
    for (int w = 0; w < W; w++) {
        Roster rs[14];
        int agent[] = {-1, -1, -1, -1};
        for (int i = 0; i < N; i++) {
            int t = owner[i], p = pos[i];
            if (t >= 0)
                rs[t].push_back(i);
            else if (agent[p] < 0 || pre[i] > pre[agent[p]])
                agent[p] = i;
        }
        auto calc = [&](int t, int rem, int add, int *chosen = nullptr) {
            if (unique && add >= 0 && waiver[pos[add]] == add)
                add = -1;
            return Score{start(rs[t], rem, add, sf, pos, exp, pts, chosen, *format),
                         start(rs[t], rem, add, sf, pos, pts, pts, nullptr, *format)};
        };
        for (int t = 0; t < teams; t++) {
            for (int p = 0; p < 4; p++)
                if (waiver[p] >= 0)
                    rs[t].push_back(waiver[p]);
            auto s = calc(t, -1, -1, started + t * stride);
            act[t] = s.act;
            mx[t] = s.best;
        }
        for (int b = 0; b < B; b++) {
            auto a = A + b * W * teams, z = Z + b * W * teams;
            copy(act, act + teams, a);
            int i = player[b], t = target[b], u = owner[i];
            double ma = mx[t], mb = ma;
            if (u >= 0) {
                auto donor = calc(u, i, agent[pos[i]]);
                a[u] = donor.act;
                if (u == t)
                    ma = donor.best;
            }
            copy(a, a + teams, z);
            if (t == u)
                z[t] = act[t];
            else if (pts[i] > 0 || exp[i] > 0) {
                auto with = calc(t, -1, i);
                z[t] = with.act;
                mb = with.best;
            }
            if (w < 14 - (W == 16))
                dm[b] += mb - ma;
        }
        if (B) {
            A += teams;
            Z += teams;
        }
        started += teams * stride;
        act += teams;
        mx += teams;
        pts += N;
        exp += N;
        owner += N;
        waiver += 4;
    }
}

// Count titles and baseline knockout path. With divisions the two winners have byes.
extern "C" void bracket_format(int B, int W, int K, const double *table, const int *fixtures,
                        const int *division, int ties, int *out, int teams) {
    const int reg = W - 3;
    for (int b = 0; b < B; b++, table += teams * W) {
        double pf[14] = {};
        for (int w = 0; w < reg; w++)
            for (int t = 0; t < teams; t++)
                pf[t] += table[w * teams + t];
        auto opp = fixtures;
        auto game = [&](int i, int j, int w) {
            return table[w * teams + i] >= table[w * teams + j] ? i : j;
        };
        for (int k = 0; k < K; k++, out += 8) {
            int wins[14] = {}, rank[14] = {};
            for (int w = 0; w < reg; w++, opp += teams) {
                auto a = table + w * teams;
                for (int i = 0; i < teams; i++)
                    wins[i] += 2 * (a[i] > a[opp[i]]) + (ties && a[i] == a[opp[i]]);
            }
            for (int i = 0; i < teams; i++) {
                int j = i;
                while (j > 0 && (wins[i] > wins[rank[j - 1]] ||
                                 (wins[i] == wins[rank[j - 1]] &&
                                  (wins[i] * 0.5 + pf[i] / 1e5) >
                                      (wins[i] * 0.5 + pf[rank[j - 1]] / 1e5)))) {
                    rank[j] = rank[j - 1];
                    --j;
                }
                rank[j] = i;
            }
            if (division[0] > 0) {
                int j = 1;
                while (j < teams && division[rank[j]] == division[rank[0]])
                    ++j;
                if (j < teams)
                    rotate(rank + 1, rank + j, rank + j + 1);
            }
            int a = game(rank[0], game(rank[3], rank[4], reg), reg + 1);
            int c = game(rank[1], game(rank[2], rank[5], reg), reg + 1);
            copy(rank, rank + 6, out);
            out[6] = game(a, c, reg + 2);
            out[7] = out[6] == a ? c : a;
        }
    }
}

// Original fixed-format ABI used by the audit and the first payout study.
extern "C" void bracket(int B, int W, int K, const double *table, const int *fixtures,
                        const int *division, int ties, int *out) {
    bracket_format(B, W, K, table, fixtures, division, ties, out, original.teams);
}
extern "C" void lineups(int W, int N, int sf, int B, const int *pos, const double *pre,
                        const double *pts, const double *exp, const int *owner, const int *waiver,
                        const int *player, const int *target, int *started, double *act, double *mx,
                        double *A, double *Z, double *dm, int unique) {
    lineups_format(W, N, sf, B, pos, pre, pts, exp, owner, waiver, player, target,
                   started, act, mx, A, Z, dm, unique, &original);
}
