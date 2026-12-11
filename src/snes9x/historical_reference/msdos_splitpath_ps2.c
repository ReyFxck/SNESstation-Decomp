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
/* Target-derived reconstruction of the PS2 path splitter (0x00105ae8).
 * The caller supplies device-prefixed paths; the duplicate slash search
 * and the leading slash insertion are intentional target behavior.
 * Four byte-copy instructions use explicit EE registers to preserve
 * GCC 3.2.2 allocation/scheduling. The remaining body is compiled C.
 * Original author-file identity has not been established. */
extern char *strcpy(char *,const char *);
extern char *strcat(char *,const char *);
extern char *strchr(const char *,int);
extern char *strrchr(const char *,int);
typedef struct { signed char a,b; } Slash;
extern const Slash slash_text;

void path_split (const char *path, char *drive, char *dir, char *fname,
		 char *ext)
{
    char scratch[1024];
    char *colon, *tail, *slash, *dot;
    strcpy(scratch,path);
    colon=strchr(scratch,':');
    if(colon) *colon=0;
    strcpy(drive,scratch);
    tail=colon+1;

    slash = strrchr (tail, '/');
    if (!slash)
	slash = strrchr (tail, '/');
    dot = strrchr (tail, '.');
    if (dot && slash && dot < slash)
	dot = 0;

    if (slash)
    {
	if (*drive && *tail != '/')
	{
	    register char *dest __asm__("$4")=dir;
            register const Slash *p __asm__("$2")=&slash_text;
            __asm__ volatile("lb $7,0(%0)\n\tlb $3,1(%0)\n\t"
                             "sb $7,0(%1)\n\tsb $3,1(%1)"
                             : : "r"(p),"r"(dir),"r"(dest)
                             : "$7","$3","memory");
	    strcat (dir, tail);
	    *(dir + (slash - tail) + 1) = 0;
	}
	else
	{
	    strcpy (dir, tail);
	    if (slash - tail == 0)
		*(dir + 1) = 0;
	    else
		*(dir + (slash - tail)) = 0;
	}

	strcpy (fname, slash + 1);
        if (dot)
	{
	    *(fname + (dot - slash) - 1) = 0;
    	    strcpy (ext, dot + 1);
	}
	else
	    *ext = 0;
    }
    else
    {
	if (*drive)
	    *(Slash *)dir=slash_text;
	else
	    *dir = 0;
	strcpy (fname, tail);
        if (dot)
        {
	    *(fname + (dot - tail)) = 0;
	    strcpy (ext, dot + 1);
        }
	else
	    *ext = 0;
    }
}
