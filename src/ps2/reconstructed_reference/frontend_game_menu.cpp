/* In-game menu reconstruction, including save/load paths and controller
 * edge detection. The empty register constraint keeps the EE pad status live. */
struct Driver {void sync();void alpha(int);void rect(int,int,int,int,int,int);
 unsigned vram();void upload(unsigned,int,int,int,int,void*,int,int);
 void texture(unsigned,int,int,int,int,int,int,int,int);
 void draw_texture(int,int,int,int,int,int,int,int,int,unsigned);
 void swap();int vblank();void done();};
struct Font {void print(int,int,int,int,unsigned long long,int,const char*);};
extern Driver *driver;extern Font font;extern struct {void *screen;} gfx;
extern struct {char a[0x21];unsigned char menu_flag;char b[0x63];unsigned char hires;} settings;
extern unsigned char sram_enabled;
#define hires settings.hires
#define menu_flag settings.menu_flag
extern int card_ready,quit_flag;
extern char memory[];
extern const char low_space[],no_state[],low_sram[],no_sram[],title[],item0[],item1[],item2[],item3[],item4[],item5[],item6[];
extern "C" void audio_volume(int);
extern "C" int padGetState(int,int);
extern "C" int padRead(int,int,void*);
extern "C" char *state_path(int);
extern "C" char *sram_path();
extern "C" int fioOpen(const char*,int);
extern "C" int fioClose(int);
extern "C" int mcGetInfo(int,int,int*,int*,int*);
extern "C" int mcSync(int,int*,int*);
extern "C" void save_state(const char*);
extern "C" void load_state(const char*);
extern "C" void save_sram(void*,const char*);
extern "C" void load_sram(void*,const char*);
extern "C" void calibrate_game();
#define CSR (*(volatile unsigned long long*)0x12001000)
#define WAIT() do {CSR=CSR&8;while(!(CSR&8)){} }while(0)
#define NOTICE(y,s) do{font.print(32,224,y,2,0x80ffffffULL,2,s);driver->swap();while(!driver->vblank()){}driver->done();for(int j=0;j<100;j++){WAIT();}}while(0)
extern "C" void game_menu(){
 unsigned char pad[32];
 int type,space,format,result;
 int menu=0;
 audio_volume(0);
 driver->sync();
 unsigned short prev=0;
 for(;;){
  driver->alpha(0);
  driver->rect(0,0,hires?512:256,hires?478:239,0,0x80000000);
  driver->upload(driver->vram(),hires?512:256,0,0,2,gfx.screen,hires?514:258,hires?478:239);
  driver->texture(driver->vram(),256,8,8,2,0,0,0,0);
  driver->draw_texture(0,0,0,0,hires?512:256,hires?478:239,hires?512:256,hires?478:239,1,0x80808080);
  driver->rect(32,32,224,192,1,0x40d08024);
  register int pad_state __asm__("$17")=padGetState(0,0);__asm__ ("" : "+r"(pad_state));if(pad_state==6){
   padRead(0,0,pad);unsigned short buttons=~((pad[2]<<8)|pad[3]);
   if((buttons&0x1000)&&!(prev&0x1000)){if(--menu<0)menu=pad_state;if(card_ready!=1){if(menu==4)menu-=4;}if(!sram_enabled){if(menu==4)menu-=2;}}
   if((buttons&0x4000)&&!(prev&0x4000)){if(++menu>6)menu=0;if(card_ready!=1){if(menu==1)menu+=4;}if(!sram_enabled){if(menu==3)menu+=2;}}
   if(buttons&0x40){
    do{padRead(0,0,pad);buttons=~((pad[2]<<8)|pad[3]);}while(buttons&0x40);
    switch(menu){
     case 0: goto finish;
     case 1: {
      int fd=fioOpen(state_path(1),1);
      if(fd<0){mcGetInfo(0,0,&type,&space,&format);mcSync(0,0,&result);if(space<100){NOTICE(88,low_space);continue;}}
      fioClose(fd);save_state(state_path(1));goto finish;
     }
     case 2:{
      int fd=fioOpen(state_path(1),1);
      if(fd>=0){fioClose(fd);load_state(state_path(1));goto finish;}
      NOTICE(96,no_state);continue;
     }
     case 3:
      mcGetInfo(0,0,&type,&space,&format);mcSync(0,0,&result);
      if(space>1){save_sram(memory,sram_path());goto finish;}
      NOTICE(88,low_sram);continue;
     case 4:{
      int fd=fioOpen(sram_path(),1);
      if(fd>=0){fioClose(fd);load_sram(memory,sram_path());goto finish;}
      NOTICE(96,no_sram);continue;
     }
     case 5:calibrate_game();break;
     case 6:quit_flag=1;menu_flag=0;return;
    }
   }
   prev=buttons;
  }
  font.print(32,224,42,2,0x80ffffffULL,2,title);
  for(int i=0;i<7;i++){
   unsigned color=i==menu?0x80ffffff:0x802060ff;
   switch(i){
    case 0:font.print(64,256,i*17+66,2,color,1,item0);break;
    case 1:if(card_ready!=1)color=0x80404040;font.print(64,256,i*17+66,2,color,1,item1);break;
    case 2:if(card_ready!=1)color=0x80404040;font.print(64,256,i*17+66,2,color,1,item2);break;
    case 3:if(card_ready!=1||!sram_enabled)color=0x80404040;font.print(64,256,i*17+66,2,color,1,item3);break;
    case 4:if(card_ready!=1||!sram_enabled)color=0x80404040;font.print(64,256,i*17+66,2,color,1,item4);break;
    case 5:font.print(64,256,i*17+66,2,color,1,item5);break;
    case 6:font.print(64,256,i*17+66,2,color,1,item6);break;
   }
  }
  driver->swap();while(!driver->vblank()){}driver->done();
 }
 finish:menu_flag=0;audio_volume(0x3fff);
}
