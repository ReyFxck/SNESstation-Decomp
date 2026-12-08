/* Target-derived GS display setup candidate, not an exact source match.
 * Retains the original NTSC/PAL branches, driver construction, framebuffer
 * setup and font upload. GCC emits four different argument schedules.
 * The empty register constraint preserves the shared Z-buffer format.
 */
struct Image {int type,width,height,pad;};
struct Driver {
 char storage[116];
 Driver();
 void mode(int,int,int,int,int,int,int,int,int,int);
 void setup();
 void clear(int);
 void alpha(int);
 void ztest(int);
 void sync();
};
struct Font {Driver *pipe;void set_pipe(Driver *p){pipe=p;} void upload(Image*,unsigned,int,int,int);};
extern struct {Driver *driver;} state;
#define driver state.driver
extern Image *font_img;
extern Font font;
extern int mode_value,width_value,height_value;
extern struct {char pad[16];int ntscx,ntscy,palx,paly;} config;
extern "C" void init_display(int width,int height,int unused,int mode) {
 if(!driver)driver=new Driver;
 register int ntsc __asm__("$12")=2;
 __asm__ ("" : "+r"(ntsc));
 mode_value=mode;width_value=width;height_value=height;
 if(mode==ntsc) { 
  if(height>256) driver->mode(width,height,config.ntscx,config.ntscy,0,5,2,1,1,mode);
  else driver->mode(width,height,config.ntscx,config.ntscy,0,5,2,0,1,mode);
 } else if(mode==3) {
  if(height>256) driver->mode(width,height,config.palx,config.paly,0,5,3,1,1,ntsc);
  else driver->mode(width,height,config.palx,config.paly,0,5,3,0,1,ntsc);
 }
 driver->setup();driver->clear(0);driver->alpha(0);driver->ztest(1);
 font.set_pipe(driver);
 font.upload(font_img,0x3c0000,font_img->width,0,0);
 driver->sync();
}
