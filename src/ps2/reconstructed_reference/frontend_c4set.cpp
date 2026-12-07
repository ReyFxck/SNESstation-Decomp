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
/* Snes9x 1.41-1 C4 command implementation and adjacent hex validator.
 * PS2 unaligned reads, signed word promotion, portable SAR, and GCC
 * built-in sqrt reproduce the original EE code generation.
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
#define READ_WORD(s) ({ uint32 v; __asm__ volatile ("lwl %0,3(%1)\n\tlwr %0,0(%1)\n\tandi %0,%0,0xffff" : "+r"(v) : "r"(s)); (int32)(v & 0xffff); })
#define WRITE_WORD(s,d) do { ((uint8*)(s))[0]=(uint8)(d); ((uint8*)(s))[1]=(uint8)((d)>>8); } while(0)
typedef signed char int8; typedef long long int64;
static inline int64 SAR(const int64 b,const int n){if(b<0)return (b>>n)|(-1LL<<(64-n));return b>>n;}
extern "C" uint8* S9xGetMemPointer(uint32);
extern short C4CosTable[],C4SinTable[];
static inline int32 SAR(const int32 b,const int n){if(b<0)return (b>>n)|(-1<<(32-n));return b>>n;}
#define READ_3WORD(s) ({ uint32 v; __asm__ volatile ("lwl %0,3(%1)\n\tlwr %0,0(%1)" : "+r"(v) : "r"(s)); (uint32)(v & 0xffffff); })

#define WRITE_3WORD(s,d) do { ((uint8*)(s))[0]=(uint8)(d); ((uint8*)(s))[1]=(uint8)((d)>>8); ((uint8*)(s))[2]=(uint8)((d)>>16); } while(0)
extern "C" {
void S9xC4ProcessSprites();void C4DrawWireFrame();void C4Op0D();void C4Op1F();void C4TransfWireFrame2();
extern short C41FXVal,C41FYVal,C41FDistVal,C41FDist,C41FAngleRes;
double sqrt(double);
void *memmove(void*,const void*,unsigned int);
extern uint8 C4TestPattern[];
}
extern "C" void S9xSetC4 (uint8 byte, uint16 Address)
{
    int i;

#ifdef DEBUGGER
    if(Settings.BGLayering) printf("%02x to %04x\n", byte, Address);
#endif
    Memory.C4RAM [Address-0x6000] = byte;
    if (Address == 0x7f4f) 
	{
        if(Memory.C4RAM[0x1f4d]==0x0e && byte<0x40 && (byte&3)==0)
		{
#ifdef DEBUGGER
            printf("Test command %02x 0e used!\n", byte);
#endif
            Memory.C4RAM[0x1f80]=byte>>2;
        }
		else
		{
            switch (byte)
			{
              case 0x00: // Sprite
                S9xC4ProcessSprites();
                break;

              case 0x01: // Draw wireframe
#ifdef DEBUGGER
                //printf("01 Draw wireframe used!\n");
                if(Memory.C4RAM[0x1f4d]!=8) printf("$7f4d=%02x, expected 08 for command 01 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                memset(Memory.C4RAM+0x300, 0, 16*12*3*4);
                C4DrawWireFrame();
                break;

              case 0x05: // Propulsion (?)
#ifdef DEBUGGER
                printf("05 Propulsion (?)!\n");
                if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 05 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                {
                    int32 tmp=0x10000;
                    if(READ_WORD(Memory.C4RAM+0x1f83)){
                        tmp=SAR((int32)((tmp/READ_WORD(Memory.C4RAM+0x1f83))*READ_WORD(Memory.C4RAM+0x1f81)), 8);
                    }
                    WRITE_WORD(Memory.C4RAM+0x1f80, (uint16)tmp);
                }
                break;

              case 0x0d: // Set vector length
#ifdef DEBUGGER
                printf("0d Set vector length!\n");
                if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 0d %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                C41FXVal=READ_WORD(Memory.C4RAM+0x1f80);
                C41FYVal=READ_WORD(Memory.C4RAM+0x1f83);
                C41FDistVal=READ_WORD(Memory.C4RAM+0x1f86);
                C4Op0D();
                WRITE_WORD(Memory.C4RAM+0x1f89, C41FXVal);
                WRITE_WORD(Memory.C4RAM+0x1f8c, C41FYVal);
                break;

              case 0x10: // Polar to rectangluar
#ifdef DEBUGGER
//                printf("10 Polar->Rect!\n");
                if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 10 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                {
                    int32 tmp=SAR((int32)READ_WORD(Memory.C4RAM+0x1f83)*C4CosTable[READ_WORD(Memory.C4RAM+0x1f80)&0x1ff]*2, 16);
                    WRITE_3WORD(Memory.C4RAM+0x1f86, tmp);
                    tmp=SAR((int32)READ_WORD(Memory.C4RAM+0x1f83)*C4SinTable[READ_WORD(Memory.C4RAM+0x1f80)&0x1ff]*2, 16);
                    WRITE_3WORD(Memory.C4RAM+0x1f89, (tmp-SAR(tmp, 6)));
                }
                break;

              case 0x13: // Polar to rectangluar
#ifdef DEBUGGER
//                printf("13 Polar->Rect!\n");
                if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 13 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                {
                    int32 tmp=SAR((int32)READ_WORD(Memory.C4RAM+0x1f83)*C4CosTable[READ_WORD(Memory.C4RAM+0x1f80)&0x1ff]*2, 8);
                    WRITE_3WORD(Memory.C4RAM+0x1f86, tmp);
                    tmp=SAR((int32)READ_WORD(Memory.C4RAM+0x1f83)*C4SinTable[READ_WORD(Memory.C4RAM+0x1f80)&0x1ff]*2, 8);
                    WRITE_3WORD(Memory.C4RAM+0x1f89, tmp);
                }
                break;

              case 0x15: // Pythagorean
#ifdef DEBUGGER
                printf("15 Pythagorean!\n");
                if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 15 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                C41FXVal=READ_WORD(Memory.C4RAM+0x1f80);
                C41FYVal=READ_WORD(Memory.C4RAM+0x1f83);
                C41FDist=(int16)sqrt((double)C41FXVal*C41FXVal + (double)C41FYVal*C41FYVal);
                WRITE_WORD(Memory.C4RAM+0x1f80, C41FDist);
                break;

              case 0x1f: // atan
#ifdef DEBUGGER
//                printf("1f atan!\n");
                if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 1f %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                C41FXVal=READ_WORD(Memory.C4RAM+0x1f80);
                C41FYVal=READ_WORD(Memory.C4RAM+0x1f83);
                C4Op1F();
                WRITE_WORD(Memory.C4RAM+0x1f86, C41FAngleRes);
                break;

              case 0x22: // Trapezoid
                {
#ifdef DEBUGGER
//                   printf("22 Trapezoid!\n");
                    if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 22 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                    int16 angle1=READ_WORD(Memory.C4RAM+0x1f8c)&0x1ff;
                    int16 angle2=READ_WORD(Memory.C4RAM+0x1f8f)&0x1ff;
#ifdef DEBUGGER
                    if(C4CosTable[angle1]==0) fprintf(stderr, "22 Trapezoid: Invalid tangent! angle1=%d\n", angle1);
                    if(C4CosTable[angle2]==0) fprintf(stderr, "22 Trapezoid: Invalid tangent! angle2=%d\n", angle2);
#endif
                    int32 tan1=(C4CosTable[angle1]!=0)?((((int32)C4SinTable[angle1])<<16)/C4CosTable[angle1]):0x80000000;
                    int32 tan2=(C4CosTable[angle2]!=0)?((((int32)C4SinTable[angle2])<<16)/C4CosTable[angle2]):0x80000000;
                    int16 y = READ_WORD(Memory.C4RAM+0x1f83) - READ_WORD(Memory.C4RAM+0x1f89);
                    int16 left, right;
                    for(int j=0; j<225; j++)
                    {
                        if(y>=0)
                        {
                            left = SAR((int32)tan1*y, 16) -
                                READ_WORD(Memory.C4RAM+0x1f80) + 
                                READ_WORD(Memory.C4RAM+0x1f86);
                            right = SAR((int32)tan2*y, 16) -
                                READ_WORD(Memory.C4RAM+0x1f80) + 
                                READ_WORD(Memory.C4RAM+0x1f86) +
                                READ_WORD(Memory.C4RAM+0x1f93);

                            if(left<0 && right<0){
                                left=1;
                                right=0;
                            } else if(left<0){
                                left=0;
                            } else if(right<0){
                                right=0;
                            }
                            if(left>255 && right>255){
                                left=255;
                                right=254;
                            } else if(left>255){
                                left=255;
                            } else if(right>255){
                                right=255;
                            }
                        }
                        else
                        {
                            left=1;
                            right=0;
                        }
                        Memory.C4RAM[j+0x800] = (uint8)left;
                        Memory.C4RAM[j+0x900] = (uint8)right;
                        y++;
                    }
                }
                break;

              case 0x25: // Multiply
#ifdef DEBUGGER
                printf("25 Multiply!\n");
                if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 25 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                { 
                    int32 foo=READ_3WORD(Memory.C4RAM+0x1f80);
                    int32 bar=READ_3WORD(Memory.C4RAM+0x1f83);
                    foo*=bar;
                    WRITE_3WORD(Memory.C4RAM+0x1f80, foo);
                }
                break;

              case 0x2d: // Transform Coords
#ifdef DEBUGGER
//                printf("2d Transform Coords!\n");
                if(Memory.C4RAM[0x1f4d]!=2) printf("$7f4d=%02x, expected 02 for command 2d %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
                if(READ_3WORD(Memory.C4RAM+0x1f8f)&0xff00ff) printf("2d transform coords: Unexpected value in $7f8f: %06x\n", READ_3WORD(Memory.C4RAM+0x1f8f));
                if(READ_3WORD(Memory.C4RAM+0x1f8c)!=0x001000) printf("0d transform coords: Unexpected value in $7f8c: %06x\n", READ_3WORD(Memory.C4RAM+0x1f8c));
#endif
                C4WFXVal=READ_WORD(Memory.C4RAM+0x1f81);
                C4WFYVal=READ_WORD(Memory.C4RAM+0x1f84);
                C4WFZVal=READ_WORD(Memory.C4RAM+0x1f87);
                C4WFX2Val=Memory.C4RAM[0x1f89];
                C4WFY2Val=Memory.C4RAM[0x1f8a];
                C4WFDist=Memory.C4RAM[0x1f8b];
                C4WFScale=READ_WORD(Memory.C4RAM+0x1f90);
                C4TransfWireFrame2();
                WRITE_WORD(Memory.C4RAM+0x1f80, C4WFXVal);
                WRITE_WORD(Memory.C4RAM+0x1f83, C4WFYVal);
                break;

              case 0x40: // Sum
#ifdef DEBUGGER
                printf("40 Sum!\n");
                if(Memory.C4RAM[0x1f4d]!=0x0e) printf("$7f4d=%02x, expected 0e for command 40 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                {
                    uint16 sum=0;
                    for(int i=0; i<0x800; sum+=Memory.C4RAM[i++]);
                    WRITE_WORD(Memory.C4RAM+0x1f80, sum);
                }
                break;

              case 0x54: // Square
#ifdef DEBUGGER
                printf("54 Square!\n");
                if(Memory.C4RAM[0x1f4d]!=0x0e) printf("$7f4d=%02x, expected 0e for command 54 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                {
                    int64 a=SAR((int64)READ_3WORD(Memory.C4RAM+0x1f80)<<40, 40);
				//	printf("%08X%08X\n", (uint32)(a>>32), (uint32)(a&0xFFFFFFFF));
                    a*=a;
				//	printf("%08X%08X\n", (uint32)(a>>32), (uint32)(a&0xFFFFFFFF));
                    WRITE_3WORD(Memory.C4RAM+0x1f83, a);
                    WRITE_3WORD(Memory.C4RAM+0x1f86, (a>>24));
                }
                break;

              case 0x5c: // Immediate Reg
#ifdef DEBUGGER
                printf("5c Immediate Reg!\n");
                if(Memory.C4RAM[0x1f4d]!=0x0e) printf("$7f4d=%02x, expected 0e for command 5c %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                for (i = 0; i < 12 * 4; i++)
                    Memory.C4RAM [i] = C4TestPattern [i];
                break;

              case 0x89: // Immediate ROM
#ifdef DEBUGGER
                printf("89 Immediate ROM!\n");
                if(Memory.C4RAM[0x1f4d]!=0x0e) printf("$7f4d=%02x, expected 0e for command 89 %02x\n", Memory.C4RAM[0x1f4d], Memory.C4RAM[0x1f4d]);
#endif
                Memory.C4RAM [0x1f80] = 0x36;
                Memory.C4RAM [0x1f81] = 0x43;
                Memory.C4RAM [0x1f82] = 0x05;
                break;

              default:
#ifdef DEBUGGER
                printf ("Unknown C4 command (%02x)\n", byte);
#endif
                break;
            }
        }
    } else if (Address == 0x7f47) {
#ifdef DEBUGGER
//        printf("C4 load memory %06x => %04x, %04x bytes\n", READ_3WORD(Memory.C4RAM+0x1f40), READ_WORD(Memory.C4RAM+0x1f45), READ_WORD(Memory.C4RAM+0x1f43));
        if(byte != 0) printf("C4 load: non-0 written to $7f47! Wrote %02x\n", byte);
        if(READ_WORD(Memory.C4RAM+0x1f45) < 0x6000 || (READ_WORD(Memory.C4RAM+0x1f45) + READ_WORD(Memory.C4RAM+0x1f43)) > 0x6c00) printf("C4 load: Dest unusual! It's %04x\n", READ_WORD(Memory.C4RAM+0x1f45));
#endif
        memmove(Memory.C4RAM+(READ_WORD(Memory.C4RAM+0x1f45)&0x1fff), 
                S9xGetMemPointer(READ_3WORD(Memory.C4RAM+0x1f40)),
                READ_WORD(Memory.C4RAM+0x1f43));
    }
}


extern "C" int is_hex(const uint8 *s, int n) {
    for (int i=0; i<n; i++) {
        int c=s[i];
        if (!(c>=48 && c<=57) && !(c>=97 && c<=102) && !(c>=65 && c<=70))
            return 0;
    }
    return 1;
}
