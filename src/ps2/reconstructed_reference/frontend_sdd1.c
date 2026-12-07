/* Target-derived PS2 S-DD1 pack loader. Related historical implementation:
 * Snes9x 1.41-1 Win32.cpp, S9xLoadSDD1Data. The PS2 variant uses fio calls
 * and target-specific paths and layout; author-file identity is unproven. */
typedef unsigned char u8;
typedef struct { char reserved[0xb028]; char ROMName[60]; u8 *SDD1Index,*SDD1Data; unsigned SDD1Entries; char rest[0x2008]; char ROMFilename[1025]; } MemoryView;
extern MemoryView Memory;
extern void free_sdd(void *);
extern void path_split(const char*,char*,char*,char*,char*);
extern void path_make(char*,const char*,const char*,const char*,const char*);
extern int strncmp(const char*,const char*,unsigned);
extern char *strcpy(char*,const char*);
extern char *strcat(char*,const char*);
extern int fioOpen(const char*,int);
extern int fioLseek(int,int,int);
extern int fioRead(int,void*,int);
extern int fioClose(int);
extern void *malloc(unsigned);
extern void free(void*);
extern int compare(const void*,const void*);
extern void qsort(void*,unsigned,unsigned,int(*)(const void*,const void*));
extern const char star[],soc[],sfa[],idx[],dat[];
void load_sdd1(void) {
 char filename[1025], index[1025], data[1025];
 char dir[1025], drive[4], name[1025], ext[1025];
 free_sdd(&Memory);
 path_split(Memory.ROMFilename,drive,dir,name,ext);
 path_make(filename,drive,dir,0,0);
 if(strncmp(Memory.ROMName,star,10)==0)strcat(filename,soc);
 else strcat(filename,sfa);
 strcpy(index,filename);strcat(index,idx);
 strcpy(data,filename);strcat(data,dat);
 int fs=fioOpen(index,1);
 int len=0;
 if (fs) {
  len=fioLseek(fs,0,2); fioLseek(fs,0,0);
  Memory.SDD1Index=malloc(len);
  fioRead(fs,Memory.SDD1Index,len);fioClose(fs);
  Memory.SDD1Entries=len/12;
  if (!(fs=fioOpen(data,1))) {
   free(Memory.SDD1Index);
   Memory.SDD1Index=0;Memory.SDD1Entries=0;
  } else {
   len=fioLseek(fs,0,2); fioLseek(fs,0,0);
   Memory.SDD1Data=malloc(len);
   fioRead(fs,Memory.SDD1Data,len);fioClose(fs);
   qsort(Memory.SDD1Index,Memory.SDD1Entries,12,compare);
  }
 }
}
