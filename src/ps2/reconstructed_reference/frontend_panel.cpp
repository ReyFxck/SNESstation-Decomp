/* Target-derived C++ reconstruction: Fixed menu panel composition, using observed GS calls.
 * Names and provider class views are inferred; original author-file identity is unproven. */
struct Driver {
 unsigned vram();
 void texture(unsigned,int,int,int,int,int,int,int,int);
 void draw_texture(int,int,int,int,int,int,int,int,int,unsigned);
 void rect(int,int,int,int,int,int);
};
extern Driver *driver;
extern "C" void clear_panel();
extern "C" void draw_panel() {
 clear_panel();
 driver->texture(driver->vram(),640,10,9,2,0,0,0,0);
 driver->draw_texture(0,0,0,0,640,480,640,480,2,0x80808080);
 driver->texture(driver->vram()+0xc4000,32,5,5,0,0,0,0,0);
 driver->rect(100,108,540,360,3,0x40d08024);
 driver->rect(124,84,516,108,3,0x40d08024);
 driver->rect(124,360,516,384,3,0x40d08024);
 driver->rect(100,108,103,360,3,0xffffffff80b95c00ULL);
 driver->rect(540,108,537,360,3,0xffffffff80b95c00ULL);
 driver->rect(124,84,516,87,3,0xffffffff80b95c00ULL);
 driver->rect(124,384,516,381,3,0xffffffff80b95c00ULL);
 driver->draw_texture(100,84,0,0,124,108,23,23,3,0x80808080);
 driver->draw_texture(540,84,0,0,516,108,23,23,3,0x80808080);
 driver->draw_texture(100,384,0,0,124,360,23,23,3,0x80808080);
 driver->draw_texture(540,384,0,0,516,360,23,23,3,0x80808080);
 driver->texture(driver->vram()+0xa0000,384,9,7,0,0,0,0,0);
 driver->draw_texture(129,7,0,0,511,75,382,68,4,0x80808080);
}
