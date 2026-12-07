/* Target-derived C++ reconstruction: Display position calibration using GS CSR and controller input.
 * Names and provider class views are inferred; original author-file identity is unproven. */
struct Driver {void line(int,int,int,int,int,int);void position(int,int);void sync();void swap();};
struct Font {void print(int,int,int,int,unsigned long long,int,const char*);};
extern Driver *driver;
extern Font font;
extern struct {char reserved[8];int x,y;} config;
extern int released;
extern const char text[];
extern "C" void clear_panel();
extern "C" int padGetState(int,int);
extern "C" int padRead(int,int,void*);
extern "C" void save_config();
#define CSR (*(volatile unsigned long long*)0x12001000)
#define WAIT() do {CSR=CSR&8;while(!(CSR&8)){} }while(0)
extern "C" void calibrate() {
 unsigned char pad[32];
 WAIT();WAIT();
 for(;;){
  clear_panel();
  driver->line(0,0,0,120,1,0x80ffffff);
  driver->line(0,0,60,0,1,0x80ffffff);
  driver->line(0,60,60,60,1,0x80ffffff);
  driver->line(639,0,579,0,1,0x80ffffff);
  driver->line(639,0,639,120,1,0x80ffffff);
  driver->line(639,60,579,60,1,0x80ffffff);
  driver->line(0,479,60,479,1,0x80ffffff);
  driver->line(0,479,0,359,1,0x80ffffff);
  driver->line(0,419,60,419,1,0x80ffffff);
  driver->line(639,479,579,479,1,0x80ffffff);
  driver->line(639,479,639,359,1,0x80ffffff);
  driver->line(639,419,579,419,1,0x80ffffff);
  font.print(0,640,224,2,0x80ffffffULL,2,text);
  if(padGetState(0,0)==6){
   padRead(0,0,pad);
   unsigned short buttons=~((pad[2]<<8)|pad[3]);
   if((buttons&0x1000)&&config.y>0)config.y--;
   if((buttons&0x4000)&&config.y<255)config.y++;
   if((buttons&0x8000)&&config.x>0)config.x--;
   if((buttons&0x2000)&&config.x<255)config.x++;
   if(buttons&0x40){if(released==1){released=0;save_config();return;}}else released=1;
  }
  driver->position(config.x,config.y);driver->sync();
  WAIT();driver->swap();
 }
}
