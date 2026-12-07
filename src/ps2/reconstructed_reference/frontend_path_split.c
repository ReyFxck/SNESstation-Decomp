/* Target-derived reconstruction of the PS2 path splitter (0x00105ae8).
 * The caller supplies device-prefixed paths; the duplicate slash search
 * and the leading slash insertion are intentional target behavior.
 * Four byte-copy instructions use explicit EE registers to preserve
 * GCC 3.2.2 allocation/scheduling. The remaining body is compiled C.
 * Original author-file identity has not been established. */
extern char *strcpy(char *,const char *);
extern char *strcat(char *,const char *);
extern char *strchr(const char *,int);
extern char *strrchr(const char *,int);
typedef struct { signed char a,b; } Slash;
extern const Slash slash_text;

void path_split(const char *path,char *drive,char *dir,char *name,char *ext) {
    char scratch[1024];
    char *colon, *tail, *slash, *dot;
    strcpy(scratch,path);
    colon=strchr(scratch,':');
    if(colon) *colon=0;
    strcpy(drive,scratch);
    tail=colon+1;
    slash=strrchr(tail,'/');
    if(!slash) slash=strrchr(tail,'/');
    dot=strrchr(tail,'.');
    if(dot && slash && dot<slash) dot=0;
    if(slash) {
        if(*drive && *tail!='/') {
            register char *dest __asm__("$4")=dir;
            register const Slash *p __asm__("$2")=&slash_text;
            __asm__ volatile("lb $7,0(%0)\n\tlb $3,1(%0)\n\t"
                             "sb $7,0(%1)\n\tsb $3,1(%1)"
                             : : "r"(p),"r"(dir),"r"(dest)
                             : "$7","$3","memory");
            strcat(dir,tail);
            dir[slash-tail+1]=0;
        } else {
            strcpy(dir,tail);
            if(slash!=tail) dir[slash-tail]=0; else dir[1]=0;
        }
        strcpy(name,slash+1);
        if(dot) {name[dot-slash-1]=0;strcpy(ext,dot+1);} else *ext=0;
    } else {
        if(*drive){*(Slash *)dir=slash_text;}else *dir=0;
        strcpy(name,tail);
        if(dot){name[dot-tail]=0;strcpy(ext,dot+1);}else *ext=0;
    }
}
