// Target-derived hybrid C++/EE assembly reconstruction, not recovered historical source.
// One explicit li initializes the UI state independently rather than reusing a constant.
// The historical compiler and linker reproduce the full target without binary patching.
struct Driver{char storage[116];Driver();void mode(int,int,int,int,int,int,int,int,int,int);void ztest(int);void scissor(int,int,int,int);};
struct Font{void print(int,int,int,int,unsigned long long,int,const char*);};
extern struct {Driver *driver;} state;
#define driver state.driver
extern Font font;
extern int released,skip_mode,list_y;
extern struct {char pad[8];int x,y;} config;
extern float selected;
extern const char inactive_msg[];
extern char current_path[],header_left[],header_right[],empty_list[],folder[],footer[],msg0[],msg1[],msg2[],msg3[],msg4[],slash[];
extern char credits_blob[];extern int credits_size;
extern void *directory_buffer;
extern char names[][256];
extern "C" void *memalign(unsigned,unsigned);
extern "C" void release(void*);
extern "C" int padGetState(int,int);
extern "C" int padRead(int,int,void*);
extern "C" void load_textures();
extern "C" int count_files(char*);
extern "C" void flush_cache();
extern "C" void options();
extern "C" void credits(const char*,int);
extern "C" void device_menu();
extern "C" void filename(int,char*);
extern "C" void draw();
extern "C" int is_dir(int);
extern "C" void wait_frame();
extern "C" int puts(const char*);
extern "C" void select_file(int,char*);
extern "C" char *strcat(char*,const char*);
extern "C" void top_level_gui(char *output){
 unsigned char pad[32];
 int start=1;released=start;register int active;__asm__("li %0,1" : "=r"(active):"r"(output),"r"(start));
 register void* buff __asm__("$2")=memalign(64,0x8ca00);__asm__("" : "+r"(buff));directory_buffer=buff;
 register Driver* d __asm__("$2")=driver;if(!d)driver=new Driver;
 if(skip_mode==1)skip_mode=0;
 else driver->mode(640,480,config.x,config.y,0,2,(*(char*)0x1fc7ff52)=='E'?3:2,1,0,0);
 load_textures();driver->ztest(1);
 reload:
 int total=count_files(current_path);
 int visible=14;if(total<14)visible=total;
 flush_cache();
 for(;;){
  if(active==1){
  if(padGetState(0,0)==6){
   padRead(0,0,pad);
   unsigned int buttons=~((pad[2]<<8)|pad[3]);
   if(total>0){
    if(buttons&0x40){if(released==active)break;}else released=active;
    if(buttons&0x1000)selected-=0.15;
    else if(buttons&0x4000)selected+=0.15;
    else if(buttons&8)selected-=1.0f;
    else if(buttons&2)selected+=1.0f;
    else if(buttons&4)selected=1.0f;
    else if(buttons&1)selected=(float)total;
   }
   if(buttons&0x10)options();
   if(buttons&0x80){credits_blob[credits_size]=0;credits(credits_blob,0x514);}
   if(buttons&0x100){device_menu();total=count_files(current_path);visible=14;if(total<14)visible=total;selected=1.0f;flush_cache();}
   if(pad[1]>>4==7){float f=(float)(pad[7]-128);if(f>32.0f){f-=32.0f;selected+=f/96.0f;}if(f< -32.0f){f+=32.0f;selected+=f/96.0f;}}
   if(selected<1.0f)selected=1.0f;
   if((int)selected>total)selected=(float)total;
  }
  start=1;int chosen=(int)selected;
  if(chosen>visible/2){start=chosen-visible/2;if(chosen>=total-visible/2+1)start=total-visible+1;}
  if(total>0)for(int i=0;i<visible;i++)filename(start+i,names[i]);
  }
  draw();
  if(active==1){
  font.print(0,120,55,4,0x80ffffffULL,2,header_left);
  font.print(540,640,55,4,0x80ffffffULL,2,header_right);
  if(total<1)font.print(100,540,237,4,0x80ffffffULL,2,empty_list);
  else{
   driver->scissor(120,84,520,390);
   for(int i=0;i<visible;i++){
    if(is_dir(start+i)==0){
     if(i==(int)selected-start)font.print(128,640,list_y+i*18,4,0x80ffffffULL,1,names[i]);
     else font.print(128,640,list_y+i*18,4,0x802060ffULL,1,names[i]);
    }else{
     int off=i*18;font.print(128,640,list_y+off,4,0x80808080ULL,1,folder);
     if(i==(int)selected-start)font.print(148,640,list_y+off,4,0x80ffffffULL,1,names[i]);
     else font.print(148,640,list_y+off,4,0x802060ffULL,1,names[i]);
    }
   }
   driver->scissor(0,0,640,480);
  }
  font.print(440,625,430,4,0x80ffffffULL,3,footer);
  }else font.print(0,640,120,4,0x80ffffffULL,2,inactive_msg);
  wait_frame();
 }
 released=0;
 puts(msg0);puts(msg1);
 if(is_dir((int)selected)!=1){puts(msg2);select_file((int)selected,output);puts(msg3);release(directory_buffer);puts(msg4);return;}
 strcat(current_path,slash);
 strcat(current_path,(char*)directory_buffer+(int)selected*144-132);
 selected=1.0f;goto reload;
}
