// Log the pregame decision on insertion, including starts worth zero points.
// Reuse the production selector and its tie order. No hindsight scoring ranks.
#include "../replay_audit/replay.cpp"
extern "C" void record(int W, int N, int sf, int B, const int *pos,
 const double *exp, const int *owners, const int *players, const int *target,
 double *starts, const Rules *rules) {
 for (int w=0; w<W; ++w, owners+=N, exp+=N) {
    Roster roster[12];
    for (int j=0;j<N;j++) if (owners[j]>=0) roster[owners[j]].push_back(j);
    for (int b=0;b<B;b++) {
        int i=players[b], t=target[b];
        if (exp[i]<=0) continue;
        int chosen[16];
        fill_n(chosen,16,-1);
        start(roster[t],-1,owners[i]==t ? -1:i,sf,pos,exp,exp,chosen,*rules);
        starts[b*W+w]+=find(chosen,chosen+16,i)!=chosen+16;
    }
 }
}
