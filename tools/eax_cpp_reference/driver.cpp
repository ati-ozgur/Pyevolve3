// Runs EAX-Single of GA-EAX (TCross, Nagata and Kobayashi 2013, https://github.com/nagata-yuichi/GA-EAX)
// on random or 2-opt parents and prints, per case, the parents, the rand() values TCross drew and the child.
// Usage: drv FILE.tsp SEED CHILDREN TWO_OPT CASES; see generate.py.
#include "env.h"
#include "cross.h"
#include "kopt.h"
#include <vector>
#include <stdio.h>
extern std::vector<int> g_rec; extern bool g_on;

static std::vector<int> toArray(TIndi& t, int N) {
  std::vector<int> a; int pre=-1, curr=0;
  for (int i=0;i<N;++i){ a.push_back(curr); int nx = (t.fLink[curr][0]!=pre)? t.fLink[curr][0] : t.fLink[curr][1]; pre=curr; curr=nx; }
  return a;
}
static void canon(TIndi& t, const std::vector<int>& a, int N) {
  for (int i=0;i<N;++i){ t.fLink[a[i]][0]=a[(i+N-1)%N]; t.fLink[a[i]][1]=a[(i+1)%N]; }
}
static void pr(const std::vector<int>& a){ printf("["); for(size_t i=0;i<a.size();++i) printf(i?",%d":"%d",a[i]); printf("]"); }

int main(int argc, char* argv[]) {
  char* file = argv[1]; int seed = atoi(argv[2]); int kids = atoi(argv[3]); int opt = atoi(argv[4]); int ncases = atoi(argv[5]);
  InitURandom(seed);
  TEvaluator* ev = new TEvaluator(); ev->SetInstance(file); int N = ev->Ncity;
  TCross* cr = new TCross(N); cr->eval = ev; cr->fNumOfPop = 100;
  TKopt* ko = new TKopt(N); ko->eval = ev; ko->SetInvNearList();
  int** freq = new int*[N]; for(int i=0;i<N;++i){ freq[i]=new int[N]; for(int j=0;j<N;++j) freq[i][j]=0; }
  int flagC[10] = {1, 1};
  TIndi a, b; a.Define(N); b.Define(N);
  for (int c=0;c<ncases;++c){
    ko->MakeRandSol(a); ko->MakeRandSol(b);
    if (opt) { ko->DoIt(a); ko->DoIt(b); }
    std::vector<int> ta = toArray(a,N), tb = toArray(b,N);
    // random rotation so that tours do not all start at city 0
    int ra = rand()%N, rb = rand()%N;
    std::vector<int> xa, xb; for(int i=0;i<N;++i){ xa.push_back(ta[(i+ra)%N]); xb.push_back(tb[(i+rb)%N]); }
    canon(a,xa,N); canon(b,xb,N); ev->DoIt(a); ev->DoIt(b);
    g_rec.clear(); g_on = true;
    cr->SetParents(a, b, flagC, kids);
    cr->DoIt(a, b, kids, 1, flagC, freq);
    g_on = false;
    ev->DoIt(a);
    printf("{\"a\":"); pr(xa); printf(",\"b\":"); pr(xb); printf(",\"kids\":%d,\"rand\":", kids); pr(g_rec);
    printf(",\"child\":"); pr(toArray(a,N)); printf(",\"length\":%d}\n", a.fEvaluationValue);
  }
  printf("MATRIX ");
  printf("["); for(int i=0;i<N;++i){ printf(i?",[":"["); for(int j=0;j<N;++j) printf(j?",%d":"%d", ev->fEdgeDis[i][j]); printf("]"); } printf("]\n");
  return 0;
}
