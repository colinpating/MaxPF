// Reuse the exact projected lineup selector. Only player ownership changes.
#include "../replay_audit/replay.cpp"

extern "C" void swapped(int W, int N, int B, const int *pos, const double *pts,
        const double *exp, const int *owner, const int *wr, const int *qb,
        const int *target, const int *opp, double *A, double *Z, int *stock,
        const Rules *format) {
    for (int w=0; w<W; w++) {
        Roster roster[12];
        for (int i=0; i<N; i++)
            if (owner[i]>=0) roster[owner[i]].push_back(i);
        for (int b=0; b<B; b++) {
            int x=wr[b], y=qb[b], t=target[b], u=opp[b];
            // De-duplicate when either team already owns one or both assets.
            int teams[]={t,u,x>=0?owner[x]:-1,y>=0?owner[y]:-1};
            for (int k=0;k<4;k++) {
                int j=teams[k];
                if (j<0 || (k>=2 && (j==t || j==u))) continue;
                Roster pool;
                int n=0;
                for (int id:roster[j]) if (id!=x && id!=y) {
                    pool.push_back(id);
                    n+=(pos[id]==0 && exp[id]>=10);
                }
                if (j==t) stock[b*W+w]=n;
                auto score = [&](int i) {
                    return start(pool,-1,i,true,pos,exp,pts,nullptr,*format);
                };
                A[(b*W+w)*12+j]=score(j==t?x:(j==u?y:-1));
                Z[(b*W+w)*12+j]=score(j==t?y:(j==u?x:-1));
            }
        }
        pts+=N; exp+=N; owner+=N;
    }
}
