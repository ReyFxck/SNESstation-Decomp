/* Target-derived C++ reconstruction: Emulation frame presentation and vertical-blank interrupt callback.
 * Names and provider class views are inferred; original author-file identity is unproven. */
struct Driver {
 void sync();void alpha(int);void rect(int,int,int,int,int,int);
 unsigned vram();void upload(unsigned,int,int,int,int,void*,int,int);
 void texture(unsigned,int,int,int,int,int,int,int,int);
 void draw_texture(int,int,int,int,int,int,int,int,int,unsigned);
 void swap();int vblank();void done();int active();void flip();
};
struct Font {void print(int,int,int,int,unsigned long long,int,const char*);};
extern Driver *driver;
extern Font font;
extern struct {char a[0x85];unsigned char hires;char b[6];unsigned char show;char c[0x9b];unsigned char blank;} settings;
extern struct {void *screen;} gfx;
extern struct {char reserved[0x10];int frames;} ippu;
extern struct {char reserved[0xb04c];int fps;} memory;
extern const char fmt[];
extern "C" int sprintf(char*,const char*,...);
extern "C" void frame() {
 char buf[16];
 driver->sync();
 if(settings.blank!=1){
  driver->alpha(0);
  driver->rect(0,0,settings.hires?512:256,settings.hires?478:239,0,0xffffffff80000000ULL);
  driver->upload(driver->vram(),settings.hires?512:256,0,0,2,gfx.screen,settings.hires?514:258,settings.hires?478:239);
  driver->texture(driver->vram(),256,8,8,2,0,0,0,0);
  driver->draw_texture(0,0,0,0,settings.hires?512:256,settings.hires?478:239,settings.hires?512:256,settings.hires?478:239,1,0x80808080);
  if(settings.show){
   sprintf(buf,fmt,ippu.frames,memory.fps);
   font.print(0,256,settings.hires?462:223,2,0x80808080ULL,1,buf);
  }
 }
 driver->sync();driver->swap();
 while(!driver->vblank()){}
 driver->done();
 if(settings.blank){
  driver->alpha(0);
  driver->rect(0,0,settings.hires?512:256,settings.hires?448:224,0,0xffffffff80000000ULL);
  driver->alpha(1);
 }
}
extern unsigned latch,period_value;
extern long long period_counter;
extern "C" void handler() {
 if(!driver->active())latch=1;
 else {driver->flip();period_value++;}
 period_counter++;
 __asm__ volatile("ei");
}
