/* STATIC OS Resurrection. Linux x86-64 PID 1 and deterministic newc writer.
 * Outside a guest only --build in a disposable working directory is accepted.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>

static void fail(const char *what) {
    fprintf(stderr,"STATIC FAILURE %s errno=%d\n",what,errno);
    if (getpid()==1) for (;;) pause();
    exit(1);
}

#ifdef MOON
#include "choice.h"
#include "fork.h"
#endif

static void run(char **cmd) {
    int status;
    pid_t pid=fork();
    if (pid<0) fail("fork");
    if (!pid) { execv(cmd[0],cmd); perror(cmd[0]); _exit(126); }
    if (waitpid(pid,&status,0)!=pid || status!=0) fail(cmd[0]);
}

static void compile(char *cc, char *src, char *out) {
#ifdef MOON_MUSL
    char *args[]={cc,"-Wl,-dynamic-linker=./lib/libc.so","-nostdlib","-nostdinc","-B.","-o",out,
                  "crt1.o","crti.o",src,"support.c","args.c","lib/libc.so","crtn.o",NULL};
#else
    char *args[]={cc,"-nostdlib","-nostdinc","-B.","-o",out,"crt1.o","crti.o",
                  src,"support.c","args.c","lib/libc.so.6","crtn.o",NULL};
#endif
    run(args);
}

static int same(const char *a, const char *b) {
    FILE *x=fopen(a,"rb"), *y=fopen(b,"rb");
    if (!x || !y) fail("compare");
    int c;
    do {
        c=fgetc(x);
        if (c!=fgetc(y)) { fclose(x); fclose(y); return 0; }
    } while (c!=EOF);
    if (ferror(x) || ferror(y)) fail("read");
    fclose(x); fclose(y);
    return 1;
}

/* Linux initramfs accepts SVR4 newc records aligned on four-byte boundaries. */
static unsigned ino;
static void pad(FILE *out, unsigned n) {
    while (n++%4) if (fputc(0,out)==EOF) fail("pad");
}
static void entry(FILE *out,const char *name, unsigned mode,const char *path) {
    FILE *in=NULL;
    unsigned size=0, length=strlen(name)+1;
    if (path) {
        in=fopen(path,"rb");
        if (!in || fseek(in,0,SEEK_END) || ftell(in)<0 || ftell(in)>16000000) fail(path);
        size=ftell(in);
        rewind(in);
    }
    int dev=mode==0020600;
    if (fprintf(out,"070701%08x%08x%08x%08x%08x%08x%08x%08x%08x%08x%08x%08x%08x",
                ++ino,mode,0,0,1,0,size,0,0,dev?5:0,dev?1:0,length,0)!=110) fail("header");
    if (fwrite(name,1,length,out)!=length) fail("name");
    pad(out,110+length);
    if (in) {
        char buf[16384];
        for (unsigned n=0;n<size;) {
            unsigned chunk=size-n<sizeof(buf)?size-n:sizeof(buf);
            if (fread(buf,1,chunk,in)!=chunk || fwrite(buf,1,chunk,out)!=chunk) fail("copy");
            n+=chunk;
        }
        fclose(in);
        pad(out,size);
    }
}
static void pack(char *profile) {
    const char *files[]={"compiler.c","support.c","args.c","crt1.o","crti.o","crtn.o",
                         "init.c","humkin.c","library.c","origin.json",NULL};
    FILE *out=fopen("next.cpio","wb");
    if (!out) fail("next.cpio");
    ino=0;
    entry(out,"dev",0040755,NULL);
    entry(out,"dev/console",0020600,NULL);
    entry(out,"lib",0040755,NULL);
    entry(out,"tmp",0041777,NULL);
#ifdef MOON_MUSL
    entry(out,"lib/libc.so",0100755,"lib/libc.so");
#else
    entry(out,"lib64",0040755,NULL);
    entry(out,"lib/libc.so.6",0100755,"lib/libc.so.6");
    entry(out,"lib64/ld-linux-x86-64.so.2",0100755,"lib64/ld-linux-x86-64.so.2");
#endif
    for (int i=0;files[i];i++) entry(out,files[i],0100644,files[i]);
#ifdef MOON
    entry(out,"parts.c",0100644,"parts.c");
    entry(out,"lineage",0100644,"new.lineage");
    if (recipe(profile)) entry(out,"recipe.c",0100644,"new.recipe.c");
#endif
    entry(out,"profile",0100644,"new.profile");
    entry(out,"cc",0100755,"new.cc");
    entry(out,"init",0100755,"new.init");
    entry(out,"tool",0100755,"new.tool");
    entry(out,"TRAILER!!!",0,NULL);
    if (fclose(out)) fail("close");
}

static void check_tool(char *path, char *value) {
    char *args[]={path,value,NULL};
    run(args);
}
static int known(char *value) {
#ifdef MOON
    if (recipe(value)) return 1;
#endif
    return !strcmp(value,"humkin") || !strcmp(value,"library");
}
static void build(char *profile) {
    if (!known(profile)) fail("profile");
    compile("./cc","compiler.c","new.cc");
    if (!same("cc","new.cc")) fail("compiler changed");
    puts("STATIC COMPILER MATCH");
    compile("./new.cc","init.c","new.init");
    if (!same("init","new.init")) fail("init changed");
    puts("STATIC INIT MATCH");
    char *src=!strcmp(profile,"humkin")?"humkin.c":"library.c";
#ifdef MOON
    lineage(profile);
    if (recipe(profile)) { generate(profile); src="new.recipe.c"; }
#endif
    compile("./new.cc",src,"new.tool");
    check_tool("./new.tool",NULL);
    FILE *f=fopen("new.profile","w");
    if (!f || fprintf(f,"%s",profile)<0 || fclose(f)) fail("profile write");
    pack(profile);
    printf("STATIC BUILT %s\n",profile);
}

#ifdef MOON
/* A proposal never writes an image. Recheck the offer at construction. */
static int resolve(char *current,char *request,char *name) {
    unsigned mib,cpus;
    if (!hardware(&mib,&cpus)) return 0;
    if (!strcmp(request,"auto")) {
        if (!plan(mib,cpus,name)) return 0;
    } else if (!strncmp(request,"add-",4)) {
        if (!fork_recipe(current,request+4,name)) return 0;
    } else {
        if (!known(request)) return 0;
        strcpy(name,request);
    }
    unsigned now,ncpu;
    if (!hardware(&now,&ncpu) || now!=mib || ncpu!=cpus || !eligible(name,now,ncpu)) return 0;
    printf("GHOT REVALIDATED %s\n",name);
    return 1;
}
#endif

/* The second emulated UART is an output stream, never a disk or network. */
static void emit(void) {
    int fd=open("/dev/ttyS1",O_WRONLY|O_NOCTTY|O_NONBLOCK);
    if (fd<0 || fcntl(fd,F_SETFL,0)<0) fail("serial open");
    struct termios t;
    if (tcgetattr(fd,&t)) fail("serial get");
    cfmakeraw(&t);
    t.c_cflag|=CLOCAL;
    t.c_cflag&=~CRTSCTS;
    cfsetspeed(&t,B115200);
    if (tcsetattr(fd,TCSANOW,&t)) fail("serial set");
    FILE *in=fopen("next.cpio","rb");
    if (!in) fail("archive");
    char buf[16384];
    size_t n;
    while ((n=fread(buf,1,sizeof(buf),in))) {
        for (size_t pos=0;pos<n;) {
            ssize_t sent=write(fd,buf+pos,n-pos);
            if (sent<0 && errno==EINTR) continue;
            if (sent<=0) fail("serial output");
            pos+=sent;
        }
    }
    if (ferror(in) || tcdrain(fd)) fail("serial drain");
    fclose(in); close(fd);
    puts("STATIC EXPORTED");
}

int main(int argc,char **argv) {
    setbuf(stdout,NULL);
    if (getpid()!=1) {
        if (argc!=3 || strcmp(argv[1],"--build")) return 2;
        build(argv[2]);
        return 0;
    }
    if (chdir("/")) fail("root");
    if (mknod("/dev/ttyS1",S_IFCHR|0600,4*256+65) && errno!=EEXIST) fail("ttyS1");
    char current[32]={0};
    FILE *f=fopen("profile","r");
    if (!f || !fgets(current,sizeof(current),f) || !known(current)) fail("read profile");
    fclose(f);
    printf("STATIC BOOT %s\n",current);
    check_tool("./tool",NULL);
    if (argc==3 && !strcmp(argv[1],"spawn")) {
#ifdef MOON
        char selected[32];
        if (!resolve(current,argv[2],selected)) fail("request held");
        build(selected);
#else
        build(argv[2]);
#endif
        emit();
        for (;;) pause();
    }
#ifdef MOON
    puts("STATIC OS / MoonKarp 004");
    puts(":plan   :build auto   :build mix-t   :build add-n   :lineage");
    puts("mix- [t title or b basename] [f fold] [d duplicates or u unique] [n number]");
#else
    puts("STATIC OS / Resurrection 003");
#endif
    puts("Paste an audio path (humkin) or name|name|other (library).");
    puts(":test   :build humkin   :build library   :export (second serial port)");
    char line[2048];
    int ready=0, exported=0;
    while (1) {
        printf("%s> ",current);
        if (!fgets(line,sizeof(line),stdin)) { clearerr(stdin); sleep(1); continue; }
        line[strcspn(line,"\r\n")]=0;
        if (!strcmp(line,":test")) check_tool("./tool",NULL);
#ifdef MOON
        else if (!strcmp(line,":plan")) {
            unsigned m,c;
            char name[32];
            if (!hardware(&m,&c) || !plan(m,c,name)) puts("HOLD hardware");
        } else if (!strcmp(line,":lineage")) {
            FILE *history=fopen("lineage","r");
            if (history) {
                while (fgets(line,sizeof(line),history)) fputs(line,stdout);
                fclose(history);
            }
        } else if (!strncmp(line,":build ",7)) {
            char name[32];
            ready=0;
            if (resolve(current,line+7,name)) { build(name); ready=1; }
            else puts("HOLD invalid recipe or insufficient hardware");
        }
#else
        else if (!strncmp(line,":build ",7) && known(line+7)) { build(line+7); ready=1; }
#endif
        else if (!strcmp(line,":export") && ready && !exported) { emit(); exported=1; }
        else if (*line==':') puts("Check command or build before export.");
        else check_tool("./tool",line);
    }
}
