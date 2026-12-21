/* Native subset of the CarpCrater track-title recipe. One input path per call. */
#include <stdio.h>
#include <string.h>
#include <strings.h>

static int title(char *path) {
    char *name = path;
    for (char *p=path; *p; ++p)
        if (*p=='/' || *p=='\\') name=p+1;
    char *ext=strrchr(name,'.');
    const char *types[]={".mp3",".wav",".flac",".ogg",".m4a",".opus",".aac",NULL};
    for (int i=0; ext && types[i]; ++i) {
        if (!strcasecmp(ext,types[i])) {
            if (ext>name) *ext=0;
            puts(name);
            return 1;
        }
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc==1) {
        char a[]="demos/Moon.wav", b[]="art/cover.png", c[]="sets/Static.MP3";
        if (!title(a) || title(b) || !title(c)) return 1;
        puts("PASS humkin");
    } else {
        for (int i=1;i<argc;i++) title(argv[i]);
    }
    return 0;
}
