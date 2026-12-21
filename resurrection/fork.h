/* reLATTE world forks adapted to a grammar. No input becomes C syntax. */
static int recipe(const char *name) {
    if (strncmp(name,"mix-",4) || !name[4]) return 0;
    const char *s=name+4;
    if (*s=='t'||*s=='b') s++;
    if (*s=='f') s++;
    if (*s=='d'||*s=='u') s++;
    if (*s=='n') s++;
    return !*s;
}

static int fork_recipe(const char *parent,const char *op,char *out) {
    const char *order="tbfdun";
    if (!recipe(parent) || !op[0] || op[1] || !strchr(order,*op)
        || strchr(parent+4,*op)) return 0;
    strcpy(out,"mix-");
    int n=4;
    for (const char *p=order;*p;p++)
        if (*op==*p || strchr(parent+4,*p)) out[n++]=*p;
    out[n]=0;
    return recipe(out);
}

/* Retain the generated translation unit alongside the reusable parts. */
static void generate(char *name) {
    if (!recipe(name)) fail("recipe");
    char *s=name+4;
    FILE *f=fopen("new.recipe.c","w");
    if (!f) fail("recipe open");
    fputs("#include \"parts.c\"\n"
          "static int apply(char *list) {\n"
          "    char *s; int printed=0, n=0;\n",f);
    if (strpbrk(s,"du")) fputs("    char *seen[512];\n",f);
    fputs("    while ((s=strsep(&list,\"|\"))) {\n",f);
    if (strchr(s,'t')) fputs("        s=audio(s);\n",f);
    if (strchr(s,'b')) fputs("        s=base(s);\n",f);
    fputs("        if (!s || !*s) continue;\n",f);
    if (strchr(s,'f')) fputs("        fold(s);\n",f);
    if (strpbrk(s,"du")) {
        fputs("        if (n>=512) return -1;\n"
              "        int count=hits(seen,n,s); seen[n++]=s;\n",f);
        fputs(strchr(s,'d')?"        if (count!=1) continue;\n":"        if (count) continue;\n",f);
    }
    fputs("        printed++;\n",f);
    if (strchr(s,'n')) fputs("        printf(\"%d. \",printed);\n",f);
    fputs("        puts(s);\n    }\n    return printed;\n}\n"
          "int main(int argc,char **argv) {\n"
          "    if (argc>1) return apply(argv[1])<0;\n"
          "    char test[]=\"A/Moon.wav|A/Moon.wav|art.png\";\n",f);
    int expected=strchr(s,'d')?1:3-!!strchr(s,'u')-!!strchr(s,'t');
    fprintf(f,"    if (apply(test)!=%d) return 1;\n    puts(\"PASS %s\");\n    return 0;\n}\n",expected,name);
    if (ferror(f) || fclose(f)) fail("recipe write");
}

static void lineage(char *name) {
    FILE *old=fopen("lineage","r"), *next=fopen("new.lineage","w");
    if (!next || (!old && getpid()==1)) fail("lineage open");
    char line[32];
    int depth=0;
    if (old) {
        while (fgets(line,sizeof(line),old)) {
            if (!strchr(line,'\n') || ++depth>40) fail("lineage limit");
            fputs(line,next);
        }
        if (ferror(old) || fclose(old)) fail("lineage read");
    }
    if (fprintf(next,"%s\n",name)<0 || ferror(next) || fclose(next)) fail("lineage write");
    printf("RELATTE FORK revision=%d recipe=%s\n",depth,name);
}
