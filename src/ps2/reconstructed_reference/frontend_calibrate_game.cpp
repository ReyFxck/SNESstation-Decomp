/* Target-derived C++ game-mode display calibration.
 * The NTSC/PAL mode checks preserve the only supported caller paths.
 * Original author-file identity is unproven. */
struct Driver {void line(int,int,int,int,int,int);void rect(int,int,int,int,int,int);void alpha(int);void position(int,int);void sync();void swap();};
struct Font {void print(int,int,int,int,unsigned long long,int,const char*);};
extern Driver *driver;
extern Font font;
extern struct {char reserved[16];int ntscx,ntscy,palx,paly;} config;
extern int mode_value,width_value,height_value;
extern int released;
extern const char text[];
extern "C" int padGetState(int,int);
extern "C" int padRead(int,int,void*);
extern "C" void save_config();
#define CSR (*(volatile unsigned long long*)0x12001000)
#define WAIT() do {CSR=CSR&8;while(!(CSR&8)){} }while(0)
extern "C" void calibrate_game() {
 unsigned char pad[32];
 int x,y;
 if(mode_value==2){x=config.ntscx;y=config.ntscy;}
 else if(mode_value==3){x=config.palx;y=config.paly;}
 WAIT();WAIT();
 int h=(height_value-(height_value*12)/16)/2;
 for(;;){
  driver->alpha(0);
  driver->rect(0,0,width_value,height_value,0,0x80000000);
  driver->alpha(1);
  driver->line(0,0,0,h*2,1,0x80ffffff);
  driver->line(0,0,width_value/8,0,1,0x80ffffff);
  driver->line(0,h,width_value/8,h,1,0x80ffffff);
  driver->line(width_value-1,0,width_value-width_value/8-1,0,1,0x80ffffff);
  driver->line(width_value-1,0,width_value-1,h*2,1,0x80ffffff);
  driver->line(width_value-1,h,width_value-width_value/8-1,h,1,0x80ffffff);
  driver->line(0,height_value-1,width_value/8,height_value-1,1,0x80ffffff);
  driver->line(0,height_value-1,0,height_value-h*2-1,1,0x80ffffff);
  driver->line(0,height_value-h-1,width_value/8,height_value-h-1,1,0x80ffffff);
  driver->line(width_value-1,height_value-1,width_value-width_value/8-1,height_value-1,1,0x80ffffff);
  driver->line(width_value-1,height_value-1,width_value-1,height_value-h*2-1,1,0x80ffffff);
  driver->line(width_value-1,height_value-h-1,width_value-width_value/8-1,height_value-h-1,1,0x80ffffff);
  font.print(0,width_value,(height_value-16)/2,2,0x80ffffffULL,2,text);
  if(padGetState(0,0)==6){
   padRead(0,0,pad);
   unsigned short buttons=~((pad[2]<<8)|pad[3]);
   if(buttons&0x1000)y-=y>0;
   if(buttons&0x4000)y+=y<255;
   if(buttons&0x8000)x-=x>0;
   if(buttons&0x2000)x+=x<255;
   if(buttons&0x40){if(released==1){
    released=0;
    if(mode_value==2){config.ntscx=x;config.ntscy=y;}
    else if(mode_value==3){config.palx=x;config.paly=y;}
    save_config();return;
   }}else released=1;
  }
  driver->position(x,y);driver->sync();
  WAIT();driver->swap();
 }
}
