// Paired team-level scenarios. Same order, seeding and brackets as
// maxpf.sim._finish for two 12-team formats, with continuous score draws.
#include <algorithm>
#include <array>
#include <cmath>
#include <numeric>
#include <vector>

namespace {
constexpr int T=12, R=5, W=14, H=5;
using Team = std::array<double,T>;
using Order = std::array<int,T>;
struct Result {
    Team place{}, weekly{};
    Order slot{};
};

// noise = 17 weeks of scores, then regular-season MaxPF residuals.
// schedule = round_robin's 14*6 pairs. Tied highs split the prize.
Result finish(const Team& strength, const double* noise, const int* schedule, const int* div,
              const double* prize) {
    Result r;
    Team wins{}, pf{};
    for (int w=0; w<W; ++w) {
        Team points;
        for (int i=0; i<T; ++i) {
            points[i] = noise[w*T+i] + strength[i];
            pf[i] += points[i];
        }
        auto high = *std::max_element(points.begin(), points.end());
        double share = prize[3] / std::count(points.begin(), points.end(), high);
        for (int i=0; i<T; ++i) if (points[i]==high) r.weekly[i] += share;
        for (int i=0; i<T; i+=2) {
            int a=schedule[w*T+i], b=schedule[w*T+i+1];
            if (points[a]==points[b]) {wins[a]+=.5; wins[b]+=.5;}
            else wins[points[a]>points[b]?a:b]++;
        }
    }
    Order order;
    std::iota(order.begin(),order.end(),0);
    std::sort(order.begin(),order.end(),[&](int i,int j){
        if (wins[i]!=wins[j]) return wins[i]>wins[j];
        return pf[i]!=pf[j] ? pf[i]>pf[j] : i<j;
    });
    // With two divisions, put the other division's best team second.
    if (div[0]!=0) {
        int j=1;
        while (div[order[j]]==div[order[0]]) ++j;
        std::rotate(order.begin()+1,order.begin()+j,order.begin()+j+1);
    }
    std::sort(order.begin()+6,order.end(),[&](int i,int j){
        const double a=pf[i]+noise[17*T+i], b=pf[j]+noise[17*T+j];
        return a!=b ? a<b : i<j;
    });
    for (int i=6;i<T;++i) r.slot[order[i]]=i-6;
    auto game=[&](int w,int& a,int& b) {
        if (noise[w*T+b]+strength[b] > noise[w*T+a]+strength[a]) std::swap(a,b);
    };
    // Seeds 1/8,4/5,2/7,3/6. Fifth-place game in semifinal week.
    int a=order[0], b=order[1], c=order[3], d=order[2], e=order[4], f=order[5];
    game(14,c,e); game(14,d,f);
    game(15,a,c); game(15,b,d); game(15,e,f);
    game(16,a,b); game(16,c,d);
    r.place[a]=prize[0]; r.place[b]=prize[1]; r.place[c]=prize[2];
    r.slot[a]=11; r.slot[b]=10; r.slot[c]=9; r.slot[d]=8; r.slot[e]=6; r.slot[f]=7;
    return r;
}

// Store only the players who could start or reach the four paid reserve
// slots. Future picks compete for FLEX or bench, never a required NFL slot.
struct Pool {
    double fixed;
    int flex;
    double skills[8], qb[4];
    explicit Pool(const double* p):fixed(*p),flex(int(p[1])) {
        std::copy_n(p+2,8,skills); std::copy_n(p+10,4,qb);
    }
    void insert(double x) {
        if (x <= skills[flex+3]) return;
        int k=flex+3;
        while (k && skills[k-1]<x) {skills[k]=skills[k-1]; --k;}
        skills[k]=x;
    }
    double score() const {
        double total=fixed;
        int k=0, j=0;
        for (;k<flex;++k) total+=skills[k];
        for (int u=0;u<4;++u) total+=.25*(skills[k]>=qb[j]?skills[k++]:qb[j++]);
        return total;
    }
};
struct Stream {
    Team finish{}, weekly{}, tail{};
};
} // namespace

// One shared mechanism for the historical one-season comparison and the
// prospective five-season simulation. Each path includes a no-trade row.
extern "C" void run(int rows,int paths,int years,double dollars,double rate,
    const double* pools,const int* rights,const double* curves,const double* weighted,
    const double* noise,const int* schedule,const int* div,const double* prize,double* out) {
    double pv[10];
    for (int i=0;i<10;++i) pv[i]=std::pow(1.+rate,-i);
    #pragma omp parallel for schedule(static) num_threads(4)
    for (int start=0;start<paths;start+=256) {
        int end=std::min(paths,start+256);
        // Within a block, re-use identical weekly scores and opponents
        // across every trade. No trade-order-dependent RNG or rounding.
        for (int row=0;row<rows;++row) {
            double* sums=out+((start/256)*rows+row)*T*4;
            for (int p=start;p<end;++p) {
                Stream stream;
                Order slots[H];
                for (int h=0;h<years;++h) {
                    const double* base=pools+(row*years+h)*T*14;
                    Team strength;
                    for (int i=0;i<T;++i) {
                        Pool pool(base+i*14);
                        Pool priced(weighted+((row*years+h)*T+i)*14);
                        if (h) {
                            // Rights array per team contains (entry, round, origin).
                            const int* q=rights+((row*H+h)*T+i)*256;
                            for (int n=*q++;n>0;--n,q+=3) {
                                int entry=q[0], rd=q[1], from=q[2];
                                const double* price=curves+((entry-1)*R*T+rd*T+slots[entry-1][from])*H;
                                pool.insert(price[h-entry]);
                                priced.insert(price[h-entry]);
                            }
                        }
                        double play=pool.score();
                        strength[i]=play/dollars;
                        // Relative career adjustment only, with identical draft slots.
                        if (years>1) stream.tail[i]+=pv[h]*(priced.score()-play);
                    }
                    int idx=p*years+h;
                    auto result=finish(strength,noise+idx*18*T,schedule+idx*W*T,div,prize);
                    slots[h]=result.slot;
                    for (int i=0;i<T;++i) {
                        stream.finish[i]+=pv[h]*result.place[i];
                        stream.weekly[i]+=pv[h]*result.weekly[i];
                    }
                    if (years>1) {
                        // Include only rookie seasons beyond the cash horizon.
                        // The last simulated season also determines draft H+1.
                        int entry=h+1;
                        for (int i=0;i<T;++i) {
                            const int* q=rights+((row*H+h)*T+i)*256+128;
                            for (int n=*q++;n>0;--n,q+=2) {
                                const double* price=curves+(h*R*T+q[0]*T+slots[h][q[1]])*H;
                                for (int age=H-entry;age<H;++age)
                                    stream.tail[i]+=price[age]*pv[entry+age];
                            }
                        }
                    }
                }
                for (int i=0;i<T;++i) {
                    double x=stream.finish[i], y=stream.weekly[i], z=stream.tail[i];
                    double* s=sums+i*4;
                    s[0]+=x; s[1]+=y; s[2]+=z;
                    // Save paired total, using the original row of this path.
                    // Base totals are stored in the trailing scratch buffer.
                    double& before=out[((paths+255)/256*rows)*T*4+p*T+i];
                    if (row==0) before=x+y+z;
                    double diff=x+y+z-before;
                    s[3]+=diff*diff;
                }
            }
        }
    }
}
