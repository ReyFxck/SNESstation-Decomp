/* Target-derived reconstruction: PS2 INI settings serialization and adjacent EE clock helper.
 * Provider names and data layout are inferred, not original author-source evidence. */
typedef struct {
 unsigned char enable,stereo;
 signed char rate;
 unsigned char alt,shoulders,framerate;
 signed char screen;
 int guix,guiy,ntscx,ntscy,palx,paly;
} Config;
extern Config config;
extern int mc_present;
extern const char path[],sound[],newline[],pad[],enable[],stereo[],rate[],alt[],shoulders[],display[],framerate[],screen[],guix[],guiy[],palx[],paly[],ntscx[],ntscy[];
extern int fioOpen(const char*,int);
extern int fioWrite(int,const void*,unsigned);
extern int fioClose(int);
extern unsigned strlen(const char*);
extern int sprintf(char*,const char*,...);
#define WRITE(s) fioWrite(fd,s,strlen(s))
#define FIELD(f,v) sprintf(buffer,f,config.v); WRITE(buffer)
void save_config(void) {
 char buffer[80];
 if(mc_present) {
  int fd=fioOpen(path,0x203);
  if(fd>=0) {
   WRITE(sound);
   FIELD(enable,enable);
   FIELD(stereo,stereo);
   FIELD(rate,rate);
   FIELD(alt,alt);
   WRITE(newline);WRITE(pad);
   FIELD(shoulders,shoulders);
   WRITE(newline);WRITE(display);
   FIELD(framerate,framerate);
   FIELD(screen,screen);
   FIELD(guix,guix);FIELD(guiy,guiy);
   FIELD(palx,palx);FIELD(paly,paly);
   FIELD(ntscx,ntscx);FIELD(ntscy,ntscy);
   fioClose(fd);
  }
 }
}
long long get_clock(long long *p) {if(p)*p=0x3c758a00;return 0x3c758a00;}
