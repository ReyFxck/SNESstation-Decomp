/* Reconstructed options menu: controller edge detection, settings changes,
 * status labels and the conditional save on exit. */
struct Driver{void sync();};
struct Font{void print(int,int,int,int,unsigned long long,int,const char*);};
extern Driver *driver;extern Font font;
extern int released,card_ready;
extern struct {unsigned char sound,stereo;char rate;unsigned char decode,skip,framerate;char region;} config;
extern const char heading[],sound[],on[],off[],stereo[],stereo_on[],stereo_off[],rate[],rate2[],rate3[],rate1[],unknown[],decode[],framerate[],fps_on[],fps_off[],region[],pal[],ntsc[],auto_region[],calibrate[],card[],disclaimer[],skip_on[],skip_off[],intro[],intro_on[],intro_off[],exit_text[];
extern "C" long padGetState(int,int);
extern "C" int padRead(int,int,void*);
extern "C" void draw_panel();
extern "C" void wait_frame();
extern "C" void calibrate_game();
extern "C" void browse_card();
extern "C" void save_config();
#define PRINT(text) font.print(212,640,i*20+145,4,color,1,text)
extern "C" void options(){
 unsigned char pad[32];
 released=0;int done=0;unsigned int old=0;int selected=0;
 do{
  if(padGetState(0,0)!=6)goto render;
  {
   padRead(0,0,pad);unsigned int buttons=~((pad[2]<<8)|pad[3]);
   if((buttons&0x1000)&&!(old&0x1000)){if(--selected<0)selected=10;}
   if((buttons&0x4000)&&!(old&0x4000)){if(++selected>10)selected=0;}
   if(!(buttons&0x40))goto release;
   if(released!=1)goto remember;
   {
    released=0;
    switch(selected){
     case 0:if(config.sound==1)config.sound=0;else config.sound=1;break;
     case 1:if(config.stereo==1)config.stereo=0;else config.stereo=1;break;
     case 2:config.rate++;if(config.rate>3)config.rate=1;break;
     case 3:if(config.decode==1)config.decode=0;else config.decode=1;break;
     case 4:if(config.framerate==1)config.framerate=0;else config.framerate=1;break;
     case 5:config.region++;if(config.region>3)config.region=1;break;
     case 6:calibrate_game();continue;
     case 7:browse_card();continue;
     case 8:case 9:if(config.skip==0)config.skip=1;else config.skip=0;break;
     case 10:done=1;break;
    }
   }
   goto remember;
 release:
   released=1;
 remember:
   old=buttons;
  }
 render:
  draw_panel();driver->sync();font.print(0,640,110,4,0x80ffffffULL,2,heading);
  for(int i=0;i<11;i++){
   unsigned color=i==selected?0x80ffffff:0x802060ff;
   #define VALUE(text) font.print(378,640,i*20+145,4,color,1,text)
   switch(i){
    case 0:PRINT(sound);if(config.sound==1)VALUE(on);else VALUE(off);break;
    case 1:PRINT(stereo);if(config.stereo==1)VALUE(stereo_on);else VALUE(stereo_off);break;
    case 2:PRINT(rate);switch(config.rate){case 1:VALUE(rate1);break;case 2:VALUE(rate2);break;case 3:VALUE(rate3);break;default:VALUE(unknown);}break;
    case 3:PRINT(decode);if(config.decode==1)VALUE(on);else VALUE(off);break;
    case 4:PRINT(framerate);if(config.framerate==1)VALUE(fps_on);else VALUE(fps_off);break;
    case 5:PRINT(region);switch(config.region){case 1:VALUE(auto_region);break;case 2:VALUE(pal);break;case 3:VALUE(ntsc);break;default:VALUE(unknown);}break;
    case 6:PRINT(calibrate);break;
    case 7:PRINT(card);break;
    case 8:PRINT(disclaimer);if(config.skip==0)VALUE(skip_off);else VALUE(skip_on);break;
    case 9:PRINT(intro);if(config.skip==0)VALUE(intro_off);else VALUE(intro_on);break;
    case 10:PRINT(exit_text);break;
   }
  }
  wait_frame();
 }while(!done);
 if(card_ready==1)save_config();
}
