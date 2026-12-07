/* Target-derived source reconstruction: Graphics framebuffer and depth-buffer allocation, clearing and VBlank registration.
 * Names and provider types are inferred; original author-file identity is unproven. */
typedef struct {void *screen,*subscreen,*zbuffer,*subzbuffer;unsigned pitch;} GFXView;
extern GFXView gfx;
extern unsigned char hires;
extern struct {void *extra_screen;} extra;
#define extra_screen extra.extra_screen
extern void *driver;
extern unsigned long long dma_addr;
extern void *memalign(unsigned,unsigned);
extern void *memset(void*,int,unsigned);
extern void fail(void) ;
extern unsigned register_callback(void*,void(*)(void));
extern void handler(void);
void init_gfx(void) {
 gfx.pitch=hires?1028:516;
 if(!gfx.screen)gfx.screen=memalign(64,gfx.pitch*(hires?478:239));
 if(!gfx.subscreen)gfx.subscreen=memalign(64,gfx.pitch*(hires?478:239));
 if(!extra_screen)extra_screen=memalign(64,gfx.pitch*(hires?478:239));
 if(!gfx.zbuffer)gfx.zbuffer=memalign(64,(gfx.pitch>>1)*(hires?478:239));
 if(!gfx.subzbuffer)gfx.subzbuffer=memalign(64,(gfx.pitch>>1)*(hires?478:239));
 if(!gfx.screen||!gfx.subscreen||!extra_screen||!gfx.zbuffer||!gfx.subzbuffer)fail();
 unsigned size=gfx.pitch*(hires?478:239);memset(gfx.screen,0,size);
 if(gfx.subscreen)memset(gfx.subscreen,0,gfx.pitch*(hires?512:256));
 if(extra_screen)memset(extra_screen,0,gfx.pitch*(hires?512:256));
 dma_addr=register_callback(driver,handler);
}
