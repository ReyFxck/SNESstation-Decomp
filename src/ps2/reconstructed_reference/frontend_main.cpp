// Target-derived hybrid C++/EE assembly reconstruction of main.
// Seven byte stores are explicitly ordered; all other instructions are compiler-generated.
// This is not historical source provenance and uses no post-compilation binary patching.
struct Driver{char storage[116];Driver();void setup();};
extern Driver *driver;
extern const char reset_args[],xsio[],xpad[],xmtap[],xmcman[],xmcserv[],libsd[],badmc[],root[],temp_path[],gui_msg[],init_error[],load_error[],rom_format[],rom_note1[],rom_note2[];
extern unsigned int magic;
struct Io {int p0,p1,p2,p3;};extern volatile Io io_state;
extern char directory[];
extern unsigned char mod0[],mod1[],mod2[];
extern unsigned int mod0_size,mod1_size,mod2_size;
extern unsigned int first_text[],second_text[];
extern int first_size,second_size,skip_disclaimer;
extern int card_ready,quit_flag,other_flag,period,samples;
extern struct {unsigned char sound;unsigned char stereo;signed char rate;unsigned char interp,unused,transparency;signed char region;} config;
typedef unsigned char bool8,uint8;typedef unsigned int uint32;typedef int int32;typedef signed char int8;typedef unsigned short uint16;
struct SSettings{
    /* CPU options */
    bool8  APUEnabled;
    bool8  Shutdown;
    uint8  SoundSkipMethod;
    long   H_Max;
    long   HBlankStart;
    long   CyclesPercentage;
    bool8  DisableIRQ;
    bool8  Paused;
    bool8  ForcedPause;
    bool8  StopEmulation;

    /* Tracing options */
    bool8  TraceDMA;
    bool8  TraceHDMA;
    bool8  TraceVRAM;
    bool8  TraceUnknownRegisters;
    bool8  TraceDSP;

    /* Joystick options */
    bool8  SwapJoypads;
    bool8  JoystickEnabled;

    /* ROM timing options (see also H_Max above) */
    bool8  ForcePAL;
    bool8  ForceNTSC;
    bool8  PAL;
    uint32 FrameTimePAL;
    uint32 FrameTimeNTSC;
    uint32 FrameTime;
    uint32 SkipFrames;

    /* ROM image options */
    bool8  ForceLoROM;
    bool8  ForceHiROM;
    bool8  ForceHeader;
    bool8  ForceNoHeader;
    bool8  ForceInterleaved;
    bool8  ForceInterleaved2;
    bool8  ForceNotInterleaved;

    /* Peripherial options */
    bool8  ForceSuperFX;
    bool8  ForceNoSuperFX;
    bool8  ForceDSP1;
    bool8  ForceNoDSP1;
    bool8  ForceSA1;
    bool8  ForceNoSA1;
    bool8  ForceC4;
    bool8  ForceNoC4;
    bool8  ForceSDD1;
    bool8  ForceNoSDD1;
    bool8  MultiPlayer5;
    bool8  Mouse;
    bool8  SuperScope;
    bool8  SRTC;
    uint32 ControllerOption;
    
    bool8  ShutdownMaster;
    bool8  MultiPlayer5Master;
    bool8  SuperScopeMaster;
    bool8  MouseMaster;
    bool8  SuperFX;
    bool8  DSP1Master;
    bool8  SA1;
    bool8  C4;
    bool8  SDD1;
	bool8  SPC7110;
	bool8  SPC7110RTC;
	bool8  OBC1;
  /*   uint8  DSPVersion; //left comented out because it may be useful later.*/
    /* Sound options */
    uint32 SoundPlaybackRate;
    bool8  TraceSoundDSP;
    bool8  Stereo;
    bool8  ReverseStereo;
    bool8  SixteenBitSound;
    int    SoundBufferSize;
    int    SoundMixInterval;
    bool8  SoundEnvelopeHeightReading;
    bool8  DisableSoundEcho;
    bool8  DisableSampleCaching;
    bool8  DisableMasterVolume;
    bool8  SoundSync;
    bool8  InterpolatedSound;
    bool8  ThreadSound;
    bool8  Mute;
    bool8  NextAPUEnabled;
    uint8  AltSampleDecode;
    bool8  FixFrequency;
    
    /* Graphics options */
    bool8  SixteenBit;
    bool8  Transparency;
    bool8  SupportHiRes;
    bool8  Mode7Interpolate;

    /* SNES graphics options */
    bool8  BGLayering;
    bool8  DisableGraphicWindows;
    bool8  ForceTransparency;
    bool8  ForceNoTransparency;
    bool8  DisableHDMA;
    bool8  DisplayFrameRate;
    bool8  DisableRangeTimeOver;

    /* Others */
    bool8  NetPlay;
    bool8  NetPlayServer;
    char   ServerName [128];
    int    Port;
    bool8  GlideEnable;
    bool8  OpenGLEnable;
    int32  AutoSaveDelay; /* Time in seconds before S-RAM auto-saved if modified. */
    bool8  ApplyCheats;
    bool8  TurboMode;
    uint32 TurboSkipFrames;
    uint32 AutoMaxSkipFrames;
    
/* Fixes for individual games */
  /*   uint32 StrikeGunnerOffsetHack; */
    bool8  PS2PortLayoutByte;
    bool8  ChuckRock;
    bool8  StarfoxHack;
    bool8  WinterGold;
    bool8  Dezaemon;
  /*   bool8  WrestlemaniaArcade; */
    bool8  BS;	/* Japanese Satellite System games. */
    bool8  DaffyDuck;
    uint8  APURAMInitialValue;
    bool8  SampleCatchup;
	bool8  JustifierMaster;
	bool8  Justifier;
	bool8  SecondJustifier;
	int8   SETA;
    bool8  TakeScreenshot;
    int8   StretchScreenshots;
	uint16 DisplayColor;
    int    SoundDriver;
    int    AIDOShmId;
};


extern SSettings settings;
extern unsigned char memory[],mem_for_fps[];
extern unsigned int cpu_flags;
extern char selected_rom[],rom_name[],str[];
extern "C" int SifIopReset(const char*,int);
extern "C" void SifInitRpc(int);
extern "C" int SifLoadModule(const char*,int,const char*);
extern "C" int mcInit(int);
extern "C" int puts(const char*);
extern "C" void loadModuleBuffer(const void*,unsigned,int,const char*);
extern "C" void CDVD_Init();
extern "C" void init_fs();
extern "C" void *memset(void*,int,unsigned);
extern "C" void load_config();
extern "C" int check_config();
extern "C" void default_config();
extern "C" void intro();
extern "C" void music_start();
extern "C" int card_setup();
extern "C" int mcDelete(int,int,const char*);
extern "C" int mcSync(int,int*,int*);
extern "C" void show_text(const char*,int);
extern "C" void top_level_gui(char*);
extern "C" int controller(int);
extern "C" void mute(int);
extern "C" long div64(long,long);
extern "C" int mem_init(void*);
extern "C" int apu_init();
extern "C" void shutdown();
extern "C" int load_rom(void*,const char*);
extern "C" void cleanup(void*);
extern "C" char *sram_path();
extern "C" void load_sram(void*,const char*);
extern "C" void flush_cache();
extern "C" void cpu_init();
extern "C" void init_display(int,int,int,int);
extern "C" void init_gfx(int,char**);
extern "C" int renderer_init();
extern "C" void clear_gfx();
extern "C" void sdd1_init();
extern "C" void open_sound(int,int,int);
extern "C" void audio_init();
extern "C" void audio_stop();
extern "C" void resume_pad();
extern "C" int sprintf(char*,const char*,...);
extern "C" void message(const char*);
extern "C" void audio_start();
extern "C" void emu_loop();
extern "C" void menu_sound(int);
extern "C" void game_menu();
extern "C" void end_frame();
extern "C" void main_candidate(int argc,char **argv){
 int result;
 driver=new Driver;
 driver->setup();
 SifIopReset(reset_args,0);SifInitRpc(0);magic=0xfc660869;
 SifLoadModule(xsio,0,0);SifLoadModule(xpad,0,0);SifLoadModule(xmtap,0,0);SifLoadModule(xmcman,0,0);SifLoadModule(xmcserv,0,0);
 if(mcInit(1)<0){puts(badmc);for(;;){}}
 SifLoadModule(libsd,0,0);
 loadModuleBuffer(mod0,mod0_size,0,0);loadModuleBuffer(mod1,mod1_size,0,0);loadModuleBuffer(mod2,mod2_size,0,0);
 CDVD_Init();register const char *p __asm__("$4")=root;__asm__("" : "+r"(p));register volatile Io* io __asm__("$3")=&io_state;io_state.p0=0;__asm__("" ::: "memory");struct Root{signed char a,b;};*(Root*)directory=*(const Root*)p;io_state.p3=0;io_state.p1=0;io_state.p2=0;init_fs();
 memset(&settings,0,328);
 for(int i=0;i<first_size/4;i++)first_text[i]^=0x96695aa5;
 for(int i=0;i<second_size/4;i++)second_text[i]^=0x96695aa5;
 load_config();if(check_config())default_config();intro();music_start();
 if((card_ready=card_setup())){mcDelete(0,0,temp_path);mcSync(0,0,&result);}
 if(skip_disclaimer!=1){((char*)first_text)[first_size]=0;show_text((char*)first_text,750);}
 for(;;){
  quit_flag=0;top_level_gui(selected_rom);puts(gui_msg);
  int ft=20000;settings.CyclesPercentage=100;settings.H_Max=1368;settings.SoundPlaybackRate=config.rate;settings.Stereo=config.stereo;settings.SkipFrames=200;settings.FrameTimeNTSC=16667;settings.SoundBufferSize=1;settings.DisableSoundEcho=0;settings.ShutdownMaster=1;settings.FrameTimePAL=ft;settings.FrameTime=ft;settings.DisableSampleCaching=0;settings.DisableMasterVolume=1;settings.Mouse=0;settings.SuperScope=0;
  if(controller(1)==1){settings.MultiPlayer5=1;settings.ControllerOption=0;}else{settings.ControllerOption=1;__asm__("" ::: "memory");settings.MultiPlayer5=1;}
  // Preserve the independent settings stores in their historical order.
  // Named output operands track the exact fields written by the seven EE stores.
  register int one __asm__("$3")=1;register unsigned char fps __asm__("$2")=config.transparency;register unsigned char interp __asm__("$5")=config.interp;settings.BGLayering=one;(*(volatile unsigned char*)&settings.AltSampleDecode)=interp;__asm__ ("sb %7,%0\n\tsb %7,%1\n\tsb %7,%2\n\tsb %7,%3\n\tsb %7,%4\n\tsb %7,%5\n\tsb %7,%6" : "=m"(settings.Transparency),"=m"(settings.SixteenBit),"=m"(settings.DSP1Master),"=m"(settings.SuperFX),"=m"(settings.C4),"=m"(settings.SA1),"=m"(settings.SDD1) : "r"(one),"r"(interp),"r"(fps) : "memory");settings.Mode7Interpolate=one;settings.DisplayFrameRate=fps;settings.SwapJoypads=0;settings.ForceTransparency=0;settings.SupportHiRes=0;settings.ApplyCheats=0;settings.SRTC=0;settings.NetPlay=0;settings.AutoSaveDelay=0;
  mute(1);settings.HBlankStart=div64(settings.H_Max<<8,342);settings.PS2PortLayoutByte=0;
  if(!mem_init(memory)||!apu_init()){puts(init_error);shutdown();}
  unsigned saved_flags=cpu_flags;
  if(!load_rom(memory,selected_rom)){puts(load_error);cleanup(memory);continue;}
  if(card_ready==1)load_sram(memory,sram_path());
  flush_cache();other_flag=0;cpu_init();cpu_flags=saved_flags;
  int region=config.region;if(region==2)goto pal;if(region>=3){__asm__("" : "+r"(region));if(region==3)goto ntsc;}if(({int off=0x8000;__asm__("" : "+r"(off));unsigned char *p=mem_for_fps;__asm__("" : "+r"(p));*(volatile int*)(p+off+0x304c);})==50)goto pal;else goto ntsc;
 pal:{
   init_display(settings.SupportHiRes?512:256,settings.SupportHiRes?478:239,0,3);period=960;
  goto sound; }
 ntsc:{init_display(settings.SupportHiRes?512:256,settings.SupportHiRes?478:239,0,2);period=800;}
 sound:
  if(settings.Stereo==1)samples=period*2;else samples=period;
  if(settings.SoundPlaybackRate==1)samples/=4;else if(settings.SoundPlaybackRate==2)samples/=2;
  init_gfx(0,argv);if(!renderer_init())shutdown();
  clear_gfx();sdd1_init();
  unsigned char sound=config.sound;if(sound==1){settings.APUEnabled=sound;settings.NextAPUEnabled=sound;open_sound(settings.SoundPlaybackRate,settings.Stereo,settings.SoundBufferSize);audio_init();}
  else{settings.APUEnabled=0;settings.NextAPUEnabled=0;mute(1);audio_stop();}
  resume_pad();sprintf(str,rom_format,rom_name,rom_note1,rom_note2);message(str);audio_start();
  while(quit_flag!=1){if(!settings.Paused)emu_loop();if(settings.Paused){mute(1);menu_sound(0);game_menu();}if(!settings.Paused)mute(0);}
  end_frame();cleanup(memory);music_start();
 }
}
