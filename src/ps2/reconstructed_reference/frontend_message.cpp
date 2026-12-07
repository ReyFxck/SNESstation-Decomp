/* Target-derived message slide. Driver is represented by its observed ABI
 * extent; the provider linker resolves its constructor and graphics methods.
 * Keep the C++ allocation so GCC emits the original unwind cleanup path. */
struct Driver {
 char storage[116];
 Driver();
 void scissor(int,int,int,int);
};
struct Font { void print(int,int,int,int,unsigned long long,int,const char *); };
extern Driver *driver;
extern Font font;
extern "C" void load_textures();
extern "C" void cdvd_stop();
extern "C" void draw();
extern "C" void wait_frame();
extern "C" void slide(const char *text,int travel) {
 int y=390;
 if (!driver)driver=new Driver;
 load_textures();
 cdvd_stop();
 for (y=390;y>390-travel;) {
   driver->scissor(0,0,640,480);
   draw();
   driver->scissor(100,116,540,358);
   font.print(132,508,y,2,0x80ffffffULL,2,text);
   --y;
   wait_frame();
 }
 driver->scissor(0,0,640,480);
}
