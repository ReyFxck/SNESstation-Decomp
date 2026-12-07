/* Target-derived reconstruction: PS2 memory-card icon.sys and associated icon-file creation.
 * Provider names and data layout are inferred, not original author-source evidence. */
typedef struct {
 char head[4]; unsigned short reserved,nl;
 unsigned unk,trans;
 unsigned bg[16];
 float lights[28];
 char title[68],view[64],copy[64],del[64],tail[512];
} IconSys;
extern IconSys icon;
extern const char dir[],path[],file[],title[],view[];
extern const char icon_data[];
extern unsigned icon_size;
extern int fioMkdir(const char*);
extern int fioOpen(const char*,int);
extern int fioClose(int);
extern int fioLseek(int,int,int);
extern int fioWrite(int,const void*,unsigned);
extern void *memset(void*,int,unsigned);
extern int sprintf(char*,const char*,...);
extern char *strcpy(char*,const char*);
extern void set_title(char*,const char*);
int make_icon(void) {
 fioMkdir(dir);
 int fd=fioOpen(path,1);int fd2;
 if(fd>=0) {
  unsigned len=fioLseek(fd,0,2);
  fioClose(fd);
  if(len>=sizeof(icon))goto icon_file;
 }
 fd=fioOpen(path,0x203);
 if(fd<0)return 0;
 memset(&icon,0,sizeof(icon));
 icon.head[0]='P';icon.head[1]='S';icon.head[2]='2';icon.head[3]='D';
 icon.trans=0;
 icon.lights[0]=0.5f;icon.lights[1]=0.5f;icon.lights[2]=0.5f;
 icon.lights[4]=0;icon.lights[5]=0.4f;icon.lights[6]=-1.0f;
 icon.lights[8]=-0.5f;icon.lights[9]=-0.5f;icon.lights[10]=0.5f;
 icon.lights[12]=0.5f;icon.lights[13]=0.5f;icon.lights[14]=0.5f;
 icon.lights[16]=0.7f;icon.lights[17]=0.7f;icon.lights[18]=0.7f;
 icon.lights[20]=0.5f;icon.lights[21]=0.5f;icon.lights[22]=0.5f;
 icon.lights[24]=1.0f;icon.lights[25]=1.0f;icon.lights[26]=1.0f;
 set_title(icon.title,title);
 icon.nl=10;
 sprintf(icon.view,view);
 strcpy(icon.copy,icon.view);
 strcpy(icon.del,icon.view);
 fioWrite(fd,&icon,sizeof(icon));fioClose(fd);
icon_file:
 fd2=fioOpen(file,1);
 if(fd2<0) {fioClose(fd2);fd2=fioOpen(file,0x203);fioWrite(fd2,icon_data,icon_size);}
 fioClose(fd2);return 1;
}
