/* Target-derived reconstruction: PS2 INI settings loader, including the C++ destructor unwind cleanup.
 * Provider names and data layout are inferred, not original author-source evidence. */
struct IniFile {
 char storage[12];
 IniFile();
 ~IniFile();
 int load(const char*);
 int get(const char*,const char*,char*);
};
struct Config {
 bool enable,stereo;
 signed char rate;
 bool alt,shoulders,framerate;
 signed char screen;
 int guix,guiy,ntscx,ntscy,palx,paly;
};
extern Config config;
extern const char path[],sound[],pad[],display[],enable[],stereo[],rate[],alt[],shoulders[],framerate[],screen[],guix[],guiy[],palx[],paly[],ntscx[],ntscy[];
extern "C" long strtol(const char*,char**,int);
#define READ(section,field) if (file.get(section,field,buffer)==1) config.field=strtol(buffer,0,10)
extern "C" void load_config() {
 char buffer[80];
 IniFile file;
 if(file.load(path)!=1)return; {
  READ(sound,enable);
  READ(sound,stereo);
  READ(sound,rate);
  READ(sound,alt);
  READ(pad,shoulders);
  READ(display,framerate);
  READ(display,screen);
  READ(display,guix);
  READ(display,guiy);
  READ(display,palx);
  READ(display,paly);
  READ(display,ntscx);
  READ(display,ntscy);
 }
}
