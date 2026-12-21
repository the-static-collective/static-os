/* Native, finite MOTIF spine for one question. See docs/Resurrection-004.md.
 * Bits in a hypothesis index encode room for history and spare CPU respectively.
 * The joint test is less informative initially and more costly than either bit.
 */
#include <sys/sysinfo.h>
#include <sched.h>

static const char *probes[]={"history","spare","both"};
static const int costs[]={100000,200000,300000}; /* millionths of a bit */
static int prediction(int h,int p) {
    return p==0 ? h&1 : p==1 ? (h>>1)&1 : h==3;
}

/* Binary entropy rounded to six places, exact domain 0 <= yes <= total <= 4. */
static int gain(int yes,int total) {
    if (!yes || yes==total) return 0;
    if (yes*2==total) return 1000000;
    return total==3 ? 918296 : 811278;
}

/* Two latest, reviewed observations per probe. -1 means absent.
 * Like source_state, a source occupies one slot even after revision.
 */
struct review { int vote[3][2]; };
static int choose(struct review *r,int *winner,int *score) {
    int alive[4]={1,1,1,1}, seen[3]={0}, contested=0;
    for (int p=0;p<3;p++) {
        int a=r->vote[p][0], b=r->vote[p][1];
        if (a>=0 && b>=0 && a!=b) { contested=1; continue; }
        int outcome=a>=0?a:b;
        if (outcome<0) continue;
        seen[p]=1;
        for (int h=0;h<4;h++) if (prediction(h,p)!=outcome) alive[h]=0;
    }
    int total=0, best=-1;
    *winner=-1; *score=0;
    for (int h=0;h<4;h++) if (alive[h]) { total++; *winner=h; }
    if (!total) return -3; /* model falsified */
    if (contested) return -2;
    if (total==1) return -1; /* verify candidate */
    *winner=-1;
    for (int p=0;p<3;p++) if (!seen[p]) {
        int yes=0;
        for (int h=0;h<4;h++) yes+=alive[h] && prediction(h,p);
        int s=gain(yes,total)-costs[p];
        if (s>*score || (s==*score && best>=0 && strcmp(probes[p],probes[best])<0)) {
            best=p; *score=s;
        }
    }
    return best<0?-4:best;
}

static int hardware(unsigned *mib,unsigned *cores) {
    struct sysinfo info;
    cpu_set_t cpus;
    CPU_ZERO(&cpus);
    if (sysinfo(&info) || sched_getaffinity(0,sizeof(cpus),&cpus)) return 0;
    *mib=((unsigned long long)info.totalram*info.mem_unit)>>20;
    *cores=0;
    for (int i=0;i<CPU_SETSIZE;i++) if (CPU_ISSET(i,&cpus)) ++*cores;
    return *cores && *mib>=320;
}

static int plan(unsigned mib,unsigned cores,char *out) {
    struct review r={{{-1,-1},{-1,-1},{-1,-1}}};
    if (!cores || mib<320) return 0;
    printf("GHOT OFFER mib=%u cpus=%u history=%s fold=%s\n",mib,cores,
           mib>=600?"eligible":"held",cores>=2?"eligible":"held");
    for (int round=0;round<4;round++) {
        int winner,score,probe=choose(&r,&winner,&score);
        if (probe==-1) {
            strcpy(out,"mix-t");
            if (winner&2) strcat(out,"f");
            if (winner&1) strcat(out,"d");
            printf("MOTIF VERIFY_HYPOTHESIS_NOT_TRUTH h%d %s\n",winner,out);
            return 1;
        }
        if (probe<0) break;
        int outcome=probe==0 ? mib>=600 : probe==1 ? cores>=2 : mib>=600 && cores>=2;
        printf("MOTIF PROBE %s score=%d outcome=%s\n",probes[probe],score,outcome?"yes":"no");
        r.vote[probe][0]=outcome;
    }
    return 0;
}

static int eligible(char *profile,unsigned mib,unsigned cores) {
    if (mib<320 || !cores) return 0;
    if (strncmp(profile,"mix-",4)) return 1;
    return (mib>=600 || !strpbrk(profile+4,"du")) && (cores>=2 || !strchr(profile+4,'f'));
}
