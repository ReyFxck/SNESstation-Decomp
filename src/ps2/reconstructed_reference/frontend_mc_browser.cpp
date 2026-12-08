// Reconstructed memory-card browser; verified against the complete linked
// target, including the 64-bit scrolling constants. Empty register
// constraints express historical compiler allocation without injecting words.
struct Driver {void scissor(int,int,int,int);};
struct Font {void print(int,int,int,int,unsigned long long,int,const char*);};
struct Entry { char prefix[16]; unsigned size; char rest[12]; char name[32]; };
extern Driver *driver;extern Font font;
extern const char path1[],path2[],sram[],size_fmt[],footer[],slot_fmt[],empty[],confirm[],delete_fmt[];
extern "C" void *memalign(unsigned,unsigned);
extern "C" void release(void*);
extern "C" void load_textures();
extern "C" void draw();
extern "C" void wait_frame();
extern "C" int padGetState(int,int);
extern "C" int padRead(int,int,void*);
extern "C" int mcGetDir(int,int,const char*,unsigned,int,void*);
extern "C" int mcSync(int,int*,int*);
extern "C" int mcDelete(int,int,const char*);
extern "C" int sprintf(char*,const char*,...);
extern "C" char *strcpy(char*,const char*);
extern "C" char *strrchr(const char*,int);
extern "C" int is_sram(const char*);
extern "C" int slot_number(const char*);
#define CSR (*(volatile unsigned long long*)0x12001000)
#define WAIT() do {CSR=CSR&8;while(!(CSR&8)){} }while(0)
extern "C" void browse_card(){
 unsigned char pad[32];char delpath[64];char slot[16],size[16],name[32];
 int result=0;int delete_result;int visible;int reload;int ignore_cancel=0;
 Entry *entries=(Entry*)memalign(64,64000);
 load_textures();
 do{
  visible=14;
  mcGetDir(0,0,path1,0,1000,entries);
  reload=0;
  mcSync(0,0,&result);
  int total=result;
  float selected=1.0f;
  mcGetDir(0,0,path2,0,1000-result,entries+result);
  mcSync(0,0,&result);
  total+=result;if(total<14)visible=total;
  do{
   register int status __asm__("$3")=padGetState(0,0);__asm__ ("" : "+r"(status));if(status==6){
    padRead(0,0,pad);
    unsigned int buttons=~((pad[2]<<8)|pad[3]);
    if(total>0){
     if(buttons&0x1000)selected-=0.15;
     else if(buttons&0x4000)selected+=0.15;
     else if(buttons&8)selected-=1.0f;
     else if(buttons&2)selected+=1.0f;
    }
    if(buttons&0x80){
     draw();font.print(100,540,205,2,0x80ffffffULL,2,confirm);wait_frame();
     for(;;){
      register int status2 __asm__("$3")=padGetState(0,0);__asm__ ("" : "+r"(status2));if(status2==6){
       padRead(0,0,pad);
       buttons=~((pad[2]<<8)|pad[3]);
       register int bit __asm__("$2")=buttons&0x100;;if(!bit){bit=buttons&0x20;;if(bit){ignore_cancel=1;break;}}else{reload=1;sprintf(delpath,delete_fmt,entries[(int)selected-1].name);mcDelete(0,0,delpath);mcSync(0,0,&delete_result);break;}
      }
      WAIT();
     }
     continue;
    }
    if(buttons&0x20){if(ignore_cancel!=1){release(entries);return;}}else ignore_cancel=0;
    if(total>0){
     float f=(float)(pad[7]-128);
     if(f>32.0f){f-=32.0f;selected+=f/96.0f;}
     if(f< -32.0f){f+=32.0f;selected+=f/96.0f;}
     if(selected<1.0f)selected=1.0f;
     if((int)selected>total)selected=(float)total;
    }
   }
   int start=1;if((int)selected>visible/2){start=(int)selected-visible/2;if((int)selected>=total-visible/2+1)start=total-visible+1;}
   draw();
   if(total<1)font.print(100,540,229,2,0x80ffffffULL,2,empty);
   else{
    driver->scissor(120,84,520,390);
    int i=0;if(visible>0){char *entry=(char*)(start*64+(unsigned)entries)-32;do{
     unsigned color=i==(int)selected-start?0x80ffffff:0x802060ff;
     strcpy(name,entry);char *dot=strrchr(name,'.');if(dot)*dot=0;
     font.print(140,640,i*18+110,2,color,1,name);
     if(is_sram(entry))font.print(385,640,i*18+110,2,color,1,sram);
     else if(slot_number(entry)){sprintf(slot,slot_fmt,slot_number(entry));font.print(385,640,i*18+110,2,color,1,slot);}
     sprintf(size,size_fmt,*(unsigned*)(entry-16)/1024);
     entry+=64;font.print(465,640,i*18+110,2,color,1,size);
    }while(++i<visible);}
    driver->scissor(0,0,640,480);
   }
   font.print(400,625,430,2,0x80ffffffULL,3,footer);
   wait_frame();
  }while(({register int r __asm__("$3")=reload;__asm__("" : "+r"(r));!r;}));
 }while(1);
}
