/* Target-derived INI lookup, section enumeration and key enumeration.
 * The allocation and early-return behavior are intentionally preserved,
 * including the target key-enumeration path which does not free its copy.
 * Original author-file identity is unproven. */
typedef struct { int flag; char *data; int size; } Ini;
extern char section_buf[], section_enum_buf[], key_enum_buf[];
extern const char section_fmt[], delimiters[], equals[], close_bracket[];
extern int sprintf(char*,const char*,...);
extern char *memalign(unsigned,unsigned);
extern char *strcpy(char*,const char*);
extern char *strtok(char*,const char*);
extern char *strstr(const char*,const char*);
extern int isspace(int);
extern int strlen(const char*);
extern char *strchr(const char*,int);
extern void free(void*);
int ini_get(Ini *ini,const char *section,const char *key,char *out){
 sprintf(section_buf,section_fmt,section);
 char *buf=memalign(64,(ini->size/64)*64+64);
 strcpy(buf,ini->data);
 char *line=strtok(buf,delimiters);
 while(line){
   while(isspace(*line))line++;
   if(strstr(line,section_buf)==line){
     strcpy(buf,ini->data+(line-buf));
     strtok(buf,delimiters);
     line=strtok(0,delimiters);
     while(line){
       while(isspace(*line))line++;
       if(*line=='[' && strchr(line,']'))break;
       if(strstr(line,key)==line){
         line+=strlen(key);
         while(isspace(*line))line++;
         if(*line=='='){
           line++;while(isspace(*line))line++;
           int i=strlen(line);
           for(;i>0;i--){if(isspace(line[i-1]))line[i-1]=0;else i=0;}
           strcpy(out,line);free(buf);return 1;
         }
       }
       line=strtok(0,delimiters);
     }
     break;
   }
   line=strtok(0,delimiters);
 }
 free(buf);return 2;
}
int ini_section(Ini *ini,char *out,int index){
 sprintf(section_enum_buf,section_fmt,out);
 char *buf=strcpy(memalign(64,(ini->size/64)*64+64),ini->data);
 char *line=strtok(buf,delimiters);
 while(line){
   while(isspace(*line))line++;
   if(*line=='['&&strchr(line,']')){
      if(--index<=0){line++;strcpy(out,strtok(line,close_bracket));free(buf);return 1;}
   }
   line=strtok(0,delimiters);
 }
 free(buf);return 2;
}
int ini_key(Ini *ini,const char *section,char *out,int index){
 sprintf(key_enum_buf,section_fmt,section);
 char *buf=memalign(64,(ini->size/64)*64+64);
 strcpy(buf,ini->data);
 char *line=strtok(buf,delimiters);
 while(line){
   while(isspace(*line))line++;
   if(strstr(line,key_enum_buf)==line){
     strcpy(buf,ini->data+(line-buf));
     strtok(buf,delimiters);
     line=strtok(0,delimiters);
     while(line){
       while(isspace(*line))line++;
       if(*line=='[' && strchr(line,']')){free(buf);return 2;}
       if(strchr(line,'=') && --index<=0){
        line=strtok(line,equals);
        int i=strlen(line);
        while(i>0){if(!isspace(line[i-1]))break;line[i-1]=0;i--;}
        strcpy(out,line);return 1;
       }
       line=strtok(0,delimiters);
     }
     return 2;
   }
   line=strtok(0,delimiters);
 }
 free(buf);return 2;
}
