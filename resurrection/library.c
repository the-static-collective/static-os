/* Find repeated names in a pasted, pipe-delimited file list. */
#include <stdio.h>
#include <string.h>

static int duplicates(char *list) {
    char *names[512], *item;
    int count=0, repeated=0;
    while ((item=strsep(&list,"|"))!=NULL) {
        if (!*item) continue;
        if (count==512) return -1;
        int hits=0;
        for (int i=0;i<count;i++) hits+=!strcmp(names[i],item);
        if (hits==1) { puts(item); repeated++; }
        names[count++]=item;
    }
    return repeated;
}

int main(int argc, char **argv) {
    if (argc==1) {
        char sample[]="book.txt|radio.md|book.txt|book.txt";
        if (duplicates(sample)!=1) return 1;
        puts("PASS library");
    } else {
        if (duplicates(argv[1])<0) return 1;
    }
    return 0;
}
