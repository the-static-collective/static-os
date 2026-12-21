/* Pure operations on one pipe-delimited input. No paths are opened. */
#include <stdio.h>
#include <strings.h>
#include <string.h>

static char *base(char *s) {
    char *name=s;
    for (;*s;s++) if (*s=='/' || *s=='\\') name=s+1;
    return name;
}

static char *audio(char *s) {
    char *name=base(s), *dot=strrchr(name,'.');
    const char *types[]={".mp3",".wav",".flac",".ogg",".m4a",".opus",".aac",NULL};
    for (int i=0;dot && types[i];i++) if (!strcasecmp(dot,types[i])) {
        if (dot!=name) *dot=0;
        return name;
    }
    return NULL;
}

static void fold(char *s) {
    for (;*s;s++) if (*s>='A' && *s<='Z') *s+='a'-'A';
}

static int hits(char **seen,int n,char *s) {
    int count=0;
    for (int i=0;i<n;i++) count+=!strcmp(seen[i],s);
    return count;
}
