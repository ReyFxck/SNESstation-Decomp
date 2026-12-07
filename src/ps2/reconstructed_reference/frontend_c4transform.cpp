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
/* Snes9x 1.41-1 C4 line transformation, reconstructed PS2 read ABI.
 * The volatile unaligned read pair fully replaces its register input;
 * the read/write constraint retains historical EE GCC allocation.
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
extern "C" void C4TransformLines(void){
    C4WFX2Val=Memory.C4RAM[0x1f83];
    C4WFY2Val=Memory.C4RAM[0x1f86];
    C4WFDist=Memory.C4RAM[0x1f89];
    C4WFScale=Memory.C4RAM[0x1f8c];

#ifdef DEBUGGER
    if(Memory.C4RAM[0x1f8a]!=0x90) printf("lines: $7f8a = %02x, expected 90\n", READ_WORD(Memory.C4RAM+0x1f8a));
#endif

    // transform vertices
    uint8 *ptr=Memory.C4RAM;
	{
		for(int i=READ_WORD(Memory.C4RAM+0x1f80); i>0; i--, ptr+=0x10)
		{
			C4WFXVal=READ_WORD(ptr+1);
	        C4WFYVal=READ_WORD(ptr+5);
		    C4WFZVal=READ_WORD(ptr+9);
			C4TransfWireFrame();

	        // displace
		    WRITE_WORD(ptr+1, C4WFXVal+0x80);
			WRITE_WORD(ptr+5, C4WFYVal+0x50);
		}
	}
    WRITE_WORD(Memory.C4RAM+0x600, 23);
    WRITE_WORD(Memory.C4RAM+0x602, 0x60);
    WRITE_WORD(Memory.C4RAM+0x605, 0x40);
    WRITE_WORD(Memory.C4RAM+0x600+8, 23);
    WRITE_WORD(Memory.C4RAM+0x602+8, 0x60);
    WRITE_WORD(Memory.C4RAM+0x605+8, 0x40);

    ptr=Memory.C4RAM+0xb02;
    uint8 *ptr2=Memory.C4RAM;
	{
	    for(int i=READ_WORD(Memory.C4RAM+0xb00); i>0; i--, ptr+=2, ptr2+=8)
		{
		    C4WFXVal=READ_WORD(Memory.C4RAM+(ptr[0]<<4)+1);
			C4WFYVal=READ_WORD(Memory.C4RAM+(ptr[0]<<4)+5);
			C4WFX2Val=READ_WORD(Memory.C4RAM+(ptr[1]<<4)+1);
			C4WFY2Val=READ_WORD(Memory.C4RAM+(ptr[1]<<4)+5);
			C4CalcWireFrame();
			WRITE_WORD(ptr2+0x600, C4WFDist?C4WFDist:1);
			WRITE_WORD(ptr2+0x602, C4WFXVal);
			WRITE_WORD(ptr2+0x605, C4WFYVal);
		}
    }
}
