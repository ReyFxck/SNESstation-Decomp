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
/* Snes9x 1.41-1 C4 OAM conversion with the PS2 unaligned read ABI.
 * The additional C mask preserves the original unsigned-word promotion.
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
#define READ_WORD(s) ({ uint32 v; __asm__ volatile ("lwl %0,3(%1)\n\tlwr %0,0(%1)\n\tandi %0,%0,0xffff" : "+r"(v) : "r"(s)); (uint32)(v & 0xffff); })
#define WRITE_WORD(s,d) do { ((uint8*)(s))[0]=(uint8)(d); ((uint8*)(s))[1]=(uint8)((d)>>8); } while(0)
typedef signed char int8;
extern "C" uint8* S9xGetMemPointer(uint32);
extern short C4CosTable[],C4SinTable[];
#define SAR(x,n) ((x)>>(n))
#define READ_3WORD(s) ({ uint32 v; __asm__ volatile ("lwl %0,3(%1)\n\tlwr %0,0(%1)" : "+r"(v) : "r"(s)); (v & 0xffffff); })
extern "C" void C4ConvOAM(void){
    uint8 *OAMptr=Memory.C4RAM+(Memory.C4RAM[0x626]<<2);
    for(uint8 *i=Memory.C4RAM+0x1fd; i>OAMptr; i-=4){
        // Clear OAM-to-be
        *i=0xe0;
    }

    uint16 globalX, globalY;
    uint8 *OAMptr2;
    int16 SprX, SprY;
    uint8 SprName, SprAttr;
    uint8 SprCount;
    
    globalX=READ_WORD(Memory.C4RAM+0x0621);
    globalY=READ_WORD(Memory.C4RAM+0x0623);
    OAMptr2=Memory.C4RAM+0x200+(Memory.C4RAM[0x626]>>2);

#ifdef DEBUGGER
    if(Memory.C4RAM[0x625]!=0) printf("$6625=%02x, expected 00\n", Memory.C4RAM[0x625]);
    if((Memory.C4RAM[0x626]>>2)!=Memory.C4RAM[0x629]) printf("$6629=%02x, expected %02x\n", Memory.C4RAM[0x629], (Memory.C4RAM[0x626]>>2));
    if(((uint16)Memory.C4RAM[0x626]<<2)!=READ_WORD(Memory.C4RAM+0x627)) printf("$6627=%04x, expected %04x\n", READ_WORD(Memory.C4RAM+0x627), ((uint16)Memory.C4RAM[0x626]<<2));
#endif

    if(Memory.C4RAM[0x0620]!=0){
        SprCount=128-Memory.C4RAM[0x626];
        uint8 offset=(Memory.C4RAM[0x626]&3)*2;
        for(int prio=0x30; prio>=0; prio-=0x10){
            uint8 *srcptr=Memory.C4RAM+0x220;
            for(int i=Memory.C4RAM[0x0620]; i>0 && SprCount>0; i--, srcptr+=16){
                if((srcptr[4]&0x30)!=prio) continue;
                SprX=READ_WORD(srcptr)-globalX;
                SprY=READ_WORD(srcptr+2)-globalY;
                SprName=srcptr[5];
                SprAttr=srcptr[4] | srcptr[0x06]; // XXX: mask bits?

                uint8 *sprptr=S9xGetMemPointer(READ_3WORD(srcptr+7));
                if(*sprptr!=0){
                    int16 X, Y;
                    for(int SprCnt=*sprptr++; SprCnt>0 && SprCount>0; SprCnt--, sprptr+=4){
                        X=(int8)sprptr[1];
                        if(SprAttr&0x40){ // flip X
                            X=-X-((sprptr[0]&0x20)?16:8);
                        }
                        X+=SprX;
                        if(X>=-16 && X<=272){
                            Y=(int8)sprptr[2];
                            if(SprAttr&0x80){
                                Y=-Y-((sprptr[0]&0x20)?16:8);
                            }
                            Y+=SprY;
                            if(Y>=-16 && Y<=224){
                                OAMptr[0]=X&0xff;
                                OAMptr[1]=(uint8)Y;
                                OAMptr[2]=SprName+sprptr[3];
                                OAMptr[3]=SprAttr^(sprptr[0]&0xc0); // XXX: Carry from SprName addition?
                                *OAMptr2 &= ~(3<<offset);
                                if(X&0x100) *OAMptr2 |= 1<<offset;
                                if(sprptr[0]&0x20) *OAMptr2 |= 2<<offset;
                                OAMptr+=4;
                                SprCount--;
                                offset=(offset+2)&6;
                                if(offset==0) OAMptr2++;
                            }
                        }
                    }
                } else if(SprCount>0){
                    OAMptr[0]=(uint8)SprX;
                    OAMptr[1]=(uint8)SprY;
                    OAMptr[2]=SprName;
                    OAMptr[3]=SprAttr;
                    *OAMptr2 &= ~(3<<offset);
                    if(SprX&0x100) *OAMptr2 |= 3<<offset;
                    else *OAMptr2 |= 2<<offset;
                    OAMptr+=4;
                    SprCount--;
                    offset=(offset+2)&6;
                    if(offset==0) OAMptr2++;
                }
            }
        }
    }
    // XXX: Copy to OAM? I doubt it.
}

