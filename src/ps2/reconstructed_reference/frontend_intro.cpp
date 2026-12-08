/* Target-derived C++ recreation of the four-stage frontend opening animation.
 * Separate loop counters reproduce the original EE register allocation. */
struct Driver {
 char storage[116];Driver();void mode(int,int,int,int,int,int,int,int,int,int);
 void setup();void clear(int);unsigned vram();
 void texture(unsigned,int,int,int,int,int,int,int,int);
 void draw_texture(int,int,int,int,int,int,int,int,int,unsigned);
 void rect(int,int,int,int,int,int);
};
extern struct {Driver *driver;} state;
#define driver state.driver
extern int already_started;
extern struct {char pad[8];int x,y;} config;
extern "C" void clear_panel();
extern "C" void load_textures();
extern "C" void wait_frame();
#define BACKGROUND(c) do {driver->texture(driver->vram(),640,10,9,2,0,0,0,0);driver->draw_texture(0,0,0,0,640,480,640,480,2,c);}while(0)
#define PANEL(y,a,b,c) do { \
 driver->texture(driver->vram()+0xc4000,32,5,5,0,0,0,0,0); \
 driver->rect(100,a,540,b,3,0x40d08024); \
 driver->rect(124,y,516,a,3,0x40d08024); \
 driver->rect(124,b,516,c,3,0x40d08024); \
 driver->rect(100,a,103,b,3,0x80b95c00); \
 driver->rect(540,a,537,b,3,0x80b95c00); \
 driver->rect(124,y,516,(y)+3,3,0x80b95c00); \
 driver->rect(124,c,516,(y)+297,3,0x80b95c00); \
 driver->draw_texture(100,y,0,0,124,a,23,23,3,(int)0x80808080); \
 driver->draw_texture(540,y,0,0,516,a,23,23,3,(int)0x80808080); \
 driver->draw_texture(100,c,0,0,124,b,23,23,3,(int)0x80808080); \
 driver->draw_texture(540,c,0,0,516,b,23,23,3,(int)0x80808080); \
 }while(0)
#define LOGO(c) do {driver->texture(driver->vram()+0xa0000,384,9,7,0,0,0,0,0);driver->draw_texture(129,7,0,0,511,75,382,68,4,c);}while(0)
#define RGB(x) ((x)|((x)<<8)|((x)<<16))
extern "C" void intro(){
 already_started=1;
 if(!driver)driver=new Driver;
 driver->mode(640,480,config.x,config.y,0,2,*(char*)0x1fc7ff52=='E'?3:2,1,0,0);
 driver->setup();load_textures();driver->clear(0);
 long fade=0;register int count=128;
 for(count=128;count>=0;count--){clear_panel();BACKGROUND(RGB(fade)|0x80000000UL);fade++;wait_frame();}
 int y=-306;
 do{clear_panel();int a=y+24,b=y+276,c=y+300;BACKGROUND((int)0x80808080);PANEL(y,a,b,c);y+=2;wait_frame();}while(y<85);
 register long level=0;register int count3=252;
 do{clear_panel();count3-=2;BACKGROUND((int)0x80808080);PANEL(84,108,360,384);LOGO(RGB(level)|(level<<24));level+=2;wait_frame();}while(count3>=0);
 int level2=254;
 do{clear_panel();BACKGROUND((int)0x80808080);PANEL(84,108,360,384);LOGO(RGB((unsigned long)(unsigned int)level2)|((unsigned long)(unsigned int)level2<<24));level2-=2;wait_frame();}while(level2>=128);
}
