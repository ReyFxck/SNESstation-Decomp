/* Target-derived GS texture and font upload sequence. These declarations
 * describe only the observed provider ABI, not complete original classes. */
struct Image {int type,width,height,pad; char data[1];};
struct Driver {
 unsigned get_vram();
 void upload(unsigned,int,int,int,int,void*,int,int);
 void flush();
 void sync_pipe();
};
struct Font {Driver *pipe;void set_pipe(Driver *p){pipe=p;} void upload_font(Image*,unsigned,int,int,int);};
extern Driver *pipe;
extern Image *bg,*tex1,*tex2,*font_img;
extern Font font;
extern "C" void load_textures() {
 pipe->upload(pipe->get_vram(),640,0,0,2,bg->data,bg->width,bg->height);
 pipe->flush();pipe->sync_pipe();
 pipe->upload(pipe->get_vram()+0xa0000,384,0,0,0,tex1->data,tex1->width,tex1->height);
 pipe->flush();pipe->sync_pipe();
 pipe->upload(pipe->get_vram()+0xc4000,32,0,0,0,tex2->data,tex2->width,tex2->height);
 pipe->flush();pipe->sync_pipe();
 font.set_pipe(pipe);
 font.upload_font(font_img,pipe->get_vram()+0xc5000,font_img->width,0,0);
}
