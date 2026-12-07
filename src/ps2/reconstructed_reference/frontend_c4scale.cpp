/*******************************************************************************
  Snes9x - Portable Super Nintendo Entertainment System (TM) emulator.

  (c) Copyright 1996 - 2003 Gary Henderson (gary.henderson@ntlworld.com) and
                            Jerremy Koot (jkoot@snes9x.com)

  (c) Copyright 2002 - 2003 Matthew Kendora and
                            Brad Jorsch (anomie@users.sourceforge.net)



  C4 x86 assembler and some C emulation code
  (c) Copyright 2000 - 2003 zsKnight (zsknight@zsnes.com),
                            _Demo_ (_demo_@zsnes.com), and
                            Nach (n-a-c-h@users.sourceforge.net)

  C4 C++ code
  (c) Copyright 2003 Brad Jorsch

  DSP-1 emulator code
  (c) Copyright 1998 - 2003 Ivar (ivar@snes9x.com), _Demo_, Gary Henderson,
                            John Weidman (jweidman@slip.net),
                            neviksti (neviksti@hotmail.com), and
                            Kris Bleakley (stinkfish@bigpond.com)

  DSP-2 emulator code
  (c) Copyright 2003 Kris Bleakley, John Weidman, neviksti, Matthew Kendora, and
                     Lord Nightmare (lord_nightmare@users.sourceforge.net

  OBC1 emulator code
  (c) Copyright 2001 - 2003 zsKnight, pagefault (pagefault@zsnes.com)
  Ported from x86 assembler to C by sanmaiwashi

  SPC7110 and RTC C++ emulator code
  (c) Copyright 2002 Matthew Kendora with research by
                     zsKnight, John Weidman, and Dark Force

  S-RTC C emulator code
  (c) Copyright 2001 John Weidman

  Super FX x86 assembler emulator code
  (c) Copyright 1998 - 2003 zsKnight, _Demo_, and pagefault

  Super FX C emulator code
  (c) Copyright 1997 - 1999 Ivar and Gary Henderson.




  Specific ports contains the works of other authors. See headers in
  individual files.

  Snes9x homepage: http://www.snes9x.com

  Permission to use, copy, modify and distribute Snes9x in both binary and
  source form, for non-commercial purposes, is hereby granted without fee,
  providing that this license information and copyright notice appear with
  all copies and any derived work.

  This software is provided 'as-is', without any express or implied
  warranty. In no event shall the authors be held liable for any damages
  arising from the use of this software.

  Snes9x is freeware for PERSONAL USE only. Commercial users should
  seek permission of the copyright holders first. Commercial use includes
  charging money for Snes9x or software derived from Snes9x.

  The copyright holders request that bug fixes and improvements to the code
  should be forwarded to them so everyone can benefit from the modifications
  in future versions.

  Super NES and Super Nintendo Entertainment System are trademarks of
  Nintendo Co., Limited and its subsidiary companies.
*******************************************************************************/
/* Snes9x 1.41-1 C4 scale/rotate, reconstructed PS2 unaligned read ABI.
 * Retains the portable signed-right-shift fallback from the original sar.h.
 */
typedef unsigned char  uint8;
typedef unsigned short uint16;
typedef signed short   int16;
typedef unsigned int   uint32;
typedef signed int     int32;

struct NativeC4Memory
{
    uint8 *reserved_00;
    uint8 *reserved_04;
    uint8 *reserved_08;
    uint8 *reserved_0c;
    uint8 *reserved_10;
    uint8 *reserved_14;
    uint8 *C4RAM; /* historical Snes9x/PS2 layout: +0x18 */
};

extern NativeC4Memory Memory __asm__("DAT_0034e2b0");
extern "C" {
extern short C4WFXVal __asm__("_DAT_00335938");
extern short C4WFYVal __asm__("_DAT_0033593a");
extern short C4WFZVal __asm__("DAT_0033593c");
extern short C4WFX2Val __asm__("DAT_0033593e");
extern short C4WFY2Val __asm__("DAT_00335940");
extern short C4WFDist __asm__("DAT_00335942");
extern short C4WFScale __asm__("DAT_00335944");

void C4TransfWireFrame();
void C4CalcWireFrame();
void *memset(void *, int, unsigned int);
}
#define READ_WORD(s) ({ uint32 v; __asm__ volatile ("lwl %0,3(%1)\n\tlwr %0,0(%1)\n\tandi %0,%0,0xffff" : "+r"(v) : "r"(s)); (uint16)(v); })
#define WRITE_WORD(s,d) do { ((uint8*)(s))[0]=(uint8)(d); ((uint8*)(s))[1]=(uint8)((d)>>8); } while(0)
typedef signed char int8;
extern "C" uint8* S9xGetMemPointer(uint32);
extern short C4CosTable[],C4SinTable[];
static inline int32 SAR(const int32 b,const int n){if(b<0)return (b>>n)|(-1<<(32-n));return b>>n;}
#define READ_3WORD(s) ({ uint32 v; __asm__ volatile ("lwl %0,3(%1)\n\tlwr %0,0(%1)\n\tsll %0,%0,8\n\tsrl %0,%0,8" : "+r"(v) : "r"(s)); v; })
extern "C" void C4DoScaleRotate(int row_padding){
    int16 A, B, C, D;

    // Calculate matrix
    int32 XScale=READ_WORD(Memory.C4RAM+0x1f8f);
    if(XScale&0x8000) XScale=0x7fff;
    int32 YScale=READ_WORD(Memory.C4RAM+0x1f92);
    if(YScale&0x8000) YScale=0x7fff;

    if(READ_WORD(Memory.C4RAM+0x1f80)==0)
	{ // no rotation
        // XXX: only do this for C and D?
        // XXX: and then only when YScale is 0x1000?
        A=(int16)XScale;
		B=0;
        C=0;
		D=(int16)YScale;
    }
	else if(READ_WORD(Memory.C4RAM+0x1f80)==128){ // 90 degree rotation
        // XXX: Really do this?
        A=0;
		B=(int16)(-YScale);
        C=(int16)XScale;
		D=0;
    } else if(READ_WORD(Memory.C4RAM+0x1f80)==256){ // 180 degree rotation
        // XXX: Really do this?
        A=(int16)(-XScale);
		B=0;
        C=0;
		D=(int16)(-YScale);
    } else if(READ_WORD(Memory.C4RAM+0x1f80)==384){ // 270 degree rotation
        // XXX: Really do this?
        A=0;
		B=(int16)YScale;
        C=(int16)(-XScale);
		D=0;
    } else {
        A=(int16)SAR(C4CosTable[READ_WORD(Memory.C4RAM+0x1f80)&0x1ff]*XScale, 15);
        B=(int16)(-SAR(C4SinTable[READ_WORD(Memory.C4RAM+0x1f80)&0x1ff]*YScale, 15));
        C=(int16)SAR(C4SinTable[READ_WORD(Memory.C4RAM+0x1f80)&0x1ff]*XScale, 15);
        D=(int16)SAR(C4CosTable[READ_WORD(Memory.C4RAM+0x1f80)&0x1ff]*YScale, 15);
    }

    // Calculate Pixel Resolution
    uint8 w=Memory.C4RAM[0x1f89]&~7;
    uint8 h=Memory.C4RAM[0x1f8c]&~7;

//    printf("%dx%d XScale=%04x YScale=%04x angle=%03x\n", w, h, XScale, YScale, READ_WORD(Memory.C4RAM+0x1f80)&0x1ff);
//    printf("Matrix: [%10g %10g]  [%04x %04x]\n", A/4096.0, B/4096.0, A&0xffff, B&0xffff);
//    printf("        [%10g %10g]  [%04x %04x]\n", C/4096.0, D/4096.0, C&0xffff, D&0xffff);

    // Clear the output RAM
    memset(Memory.C4RAM, 0, (w+row_padding/4)*h/2);

    int32 Cx=(int16)READ_WORD(Memory.C4RAM+0x1f83);
    int32 Cy=(int16)READ_WORD(Memory.C4RAM+0x1f86);

#ifdef DEBUGGER
    if(Memory.C4RAM[0x1f97]!=0) printf("$7f97=%02x, expected 00\n", Memory.C4RAM[0x1f97]);
    if((Cx&~1)!=w/2 || (Cy&~1)!=h/2) printf("Center is not middle of image! (%d, %d) != (%d, %d)\n", Cx, Cy, w/2, h/2);
#endif

    // Calculate start position (i.e. (Ox, Oy) = (0, 0))
    // The low 12 bits are fractional, so (Cx<<12) gives us the Cx we want in
    // the function. We do Cx*A etc normally because the matrix parameters
    // already have the fractional parts.
    int32 LineX=(Cx<<12) - Cx*A - Cx*B;
    int32 LineY=(Cy<<12) - Cy*C - Cy*D;
    
    // Start loop
    uint32 X, Y;
    uint8 byte;
    int outidx=0;
    uint8 bit=0x80;
    for(int y=0; y<h; y++){
        X=LineX;
        Y=LineY;
        for(int x=0; x<w; x++){
            if((X>>12)>=w || (Y>>12)>=h){
                byte=0;
            } else {
                uint32 addr=(Y>>12)*w+(X>>12);
                byte=Memory.C4RAM[0x600+(addr>>1)];
                if(addr&1) byte>>=4;
            }

            // De-bitplanify
            if(byte&1) Memory.C4RAM[outidx]|=bit;
            if(byte&2) Memory.C4RAM[outidx+1]|=bit;
            if(byte&4) Memory.C4RAM[outidx+16]|=bit;
            if(byte&8) Memory.C4RAM[outidx+17]|=bit;

            bit>>=1;
            if(bit==0){
                bit=0x80;
                outidx+=32;
            }
            
            X+=A; // Add 1 to output x => add an A and a C
            Y+=C;
        }
        outidx+=2+row_padding;
        if(outidx&0x10){
            outidx&=~0x10;
        } else {
            outidx-=w*4+row_padding;
        }
        LineX+=B; // Add 1 to output y => add a B and a D
        LineY+=D;
    }
}

