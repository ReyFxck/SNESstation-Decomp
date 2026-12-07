/* Target-derived source reconstruction: Memory-card directory and capacity validation with interactive retry/cancel.
 * Names and provider types are inferred; original author-file identity is unproven. */
struct Driver {void rect(int,int,int,int,int,int);};
struct Font {void print(int,int,int,int,unsigned long long,int,const char*);};
extern Driver *driver;
extern Font font;
extern int card_exists;
extern const char card_path[],no_card[],insert[],cancel[],no_space[];
extern "C" void load_textures();
extern "C" int probe_card();
extern "C" int make_icon();
extern "C" int mcGetDir(int,int,const char*,unsigned,int,void*);
extern "C" int mcSync(int,int*,int*);
extern "C" int mcGetInfo(int,int,int*,int*,int*);
extern "C" int padGetState(int,int);
extern "C" void cdvd_stop();
extern "C" void draw();
extern "C" void wait_frame();
extern "C" int padRead(int,int,void*);
extern "C" int check_card() {
 char dir[64];unsigned char pad[32];
 int result,type,free_space,format;
 load_textures();card_exists=0;
 if(probe_card()){
  mcGetDir(0,0,card_path,0,1,dir);mcSync(0,0,&result);
  if(result>0){card_exists=1;return 1;}
  mcGetInfo(0,0,&type,&free_space,&format);mcSync(0,0,&result);
  if(type==2&&free_space>=100)return make_icon();
 }
 padGetState(0,0);cdvd_stop();
 mcGetInfo(0,0,&type,&free_space,&format);mcSync(0,0,&result);
 while(!(type==2&&free_space>=100)){
  driver->rect(0,0,640,480,0,0xffffffff80000000ULL);
  draw();
  if(type!=2)font.print(0,640,120,2,0x80ffffffULL,2,no_card);
  if(type==2&&free_space<100)font.print(0,640,120,2,0x80ffffffULL,2,no_space);
  font.print(0,640,160,2,0x80ffffffULL,2,insert);
  font.print(0,640,200,2,0x80ffffffULL,2,cancel);
  padRead(0,0,pad);
  if((~((pad[2]<<8)|pad[3]))&0x10)return 0;
  wait_frame();
  mcGetInfo(0,0,&type,&free_space,&format);mcSync(0,0,&result);
 }
  {
   mcGetDir(0,0,card_path,0,1,dir);mcSync(0,0,&result);
   if(result>0){card_exists=1;} if(result<=0)make_icon();return 1;
  }
}
