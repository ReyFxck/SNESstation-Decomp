/* Target-derived PS2 file object and frame synchronization routines.
 * Original author source is not known; exact extents checked by the proof gate. */
typedef struct Obj {void *vtable;void *owned;} Obj;
extern char vtable[];
extern void release(void *);
extern void delete_obj(void *);
extern char fmt[];
void destroy(Obj *obj) {obj->vtable=vtable;if(obj->owned)release(obj->owned);}
void destroy_delete(Obj *obj) {obj->vtable=vtable;if(obj->owned)release(obj->owned);delete_obj(obj);}
void format(Obj *obj,void *a,void *b) {(*(void (**)(Obj*,char*,void*,void*))((char*)obj->vtable+12))(obj,fmt,a,b);}
typedef struct { char reserved[6]; unsigned char render; char pad[13]; unsigned skipped, frames; } IPPUView;
typedef struct {char reserved[0xb04c]; int fps;} MemoryView;
extern MemoryView memory;
extern IPPUView ippu;
extern unsigned skip_frames, latch; extern volatile unsigned period_value, period_previous;
extern volatile long long period_counter;
extern unsigned char audio_active;
extern unsigned audio_arg0,audio_arg1;
extern char audio_state[], volume_state[], volume_work[];
extern void mix_audio(void *,unsigned);
extern void set_volume(void *,void *,unsigned,unsigned);
void sync_speed(void) {
 if(skip_frames==200) {
   if(latch==1){latch=0;ippu.render=0;ippu.skipped++;}
   else {ippu.render=1;ippu.skipped=0;}
 }else {
   if(period_counter>=memory.fps) {
     period_counter=0; { unsigned v=period_value; period_value=0; period_previous=v; }
   }
   if(++ippu.frames>=skip_frames) {ippu.skipped=0;ippu.frames=0;ippu.render=1;}
   else { ippu.render=0;ippu.skipped++; }
 }
 if(audio_active==1){mix_audio(audio_state,audio_arg0);set_volume(volume_state,volume_work,audio_arg1,1);}
}
typedef struct { void *vtable; char *buffer; int length; } FileObj;
extern int fioOpen(const char *,int);
extern int fioLseek(int,int,int);
extern int fioClose(int);
extern int fioRead(int,void*,int);
extern void *memalign(unsigned,unsigned);
extern void *memset(void*,int,unsigned);
int load_file(FileObj *obj,const char *path) {
 int fd=fioOpen(path,1);
 if(fd<0)return 2;
 int length=fioLseek(fd,0,2);
 obj->length=length;
 if(!length){fioClose(fd);return 2;}
 int alloc=(length/64)*64+64;
 obj->buffer=memalign(64,alloc);
 memset(obj->buffer,255,alloc);
 fioLseek(fd,0,0);
 fioRead(fd,obj->buffer,obj->length);
 obj->buffer[obj->length]=0;
 fioClose(fd);
 return 1;
}

extern void padInit(int);
extern void mtap_init(void);
extern int mtap_open(int);
extern int mtap_get(int);
extern void padPortOpen(int,int,void*);
extern void pad_open(int,int);
extern void *pad_buffers[5];
extern int multitap_active;
void controller_init(void) {
 int i;
 padInit(0);mtap_init();
 for(i=0;i<5;i++)if(!pad_buffers[i])pad_buffers[i]=memalign(64,256);
 mtap_open(1);
 if(mtap_get(1)==1)multitap_active=1;else multitap_active=0;
 padPortOpen(0,0,pad_buffers[0]);padPortOpen(1,0,pad_buffers[1]);
 if(multitap_active==1){padPortOpen(1,1,pad_buffers[2]);padPortOpen(1,2,pad_buffers[3]);padPortOpen(1,3,pad_buffers[4]);}
 pad_open(0,0);pad_open(1,0);
 if(multitap_active==1){pad_open(1,1);pad_open(1,2);pad_open(1,3);}
}
extern int padGetState(int,int);
extern int padRead(int,int,void*);
extern unsigned char swap_buttons, soft_reset;
unsigned read_joypad(unsigned idx) {
 unsigned result=0x80000000;
 unsigned char pad[32];
 switch(idx) {
 case 0: case 1:
  if(padGetState(idx,0)!=6)return 0;
  if(!padRead(idx,0,pad))return 0;
  break;
 case 2:
  if(multitap_active!=1)return 0;
  if(padGetState(1,1)!=6)return 0;
  if(!padRead(1,1,pad))return 0;
  break;
 case 3:
  if(multitap_active!=1)return 0;
  if(padGetState(1,2)!=6)return 0;
  if(!padRead(1,2,pad))return 0;
  break;
 case 4:
  if(multitap_active!=1)return 0;
  if(padGetState(1,3)!=6)return 0;
  if(!padRead(1,3,pad))return 0;
  break;
 default:return 0;
 }
 unsigned short buttons=~((pad[2]<<8)|pad[3]);
 unsigned mode=pad[1]>>4;
 if(buttons&0x1000)result|=0x800;
 if(buttons&0x4000)result|=0x400;
 if(buttons&0x8000)result|=0x200;
 if(buttons&0x2000)result|=0x100;
 if(mode==7) {
  if(pad[6]<32)result|=0x200;
  if(pad[6]>224)result|=0x100;
  if(pad[7]>224)result|=0x400;
  if(pad[7]<32)result|=0x800;
 }
 if(buttons&0x10)result|=0x40;
 if(buttons&0x40)result|=0x8000;
 if(buttons&0x80)result|=0x4000;
 if(buttons&0x20)result|=0x80;
 if(buttons&0x800)result|=0x1000;
 if(buttons&0x100)result|=0x2000;
 if(!swap_buttons) {
  if(buttons&1)result|=0x20;
  if(buttons&2)result|=0x10;
  if((buttons&12)==12){soft_reset=1;return result;}
 } else {
  if(buttons&4)result|=0x20;
  if(buttons&8)result|=0x10;
  if((buttons&1)&&(buttons&2)){soft_reset=1;return result;}
 }
 return result;
}
