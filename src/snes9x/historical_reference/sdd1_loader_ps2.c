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
/* Target-derived PS2 S-DD1 pack loader. Related historical implementation:
 * Snes9x 1.41-1 Win32.cpp, S9xLoadSDD1Data. The PS2 variant uses fio calls
 * and target-specific paths and layout; author-file identity is unproven. */
typedef unsigned char u8;
typedef struct { char reserved[0xb028]; char ROMName[60]; u8 *SDD1Index,*SDD1Data; unsigned SDD1Entries; char rest[0x2008]; char ROMFilename[1025]; } MemoryView;
extern MemoryView Memory;
extern void free_sdd(void *);
extern void path_split(const char*,char*,char*,char*,char*);
extern void path_make(char*,const char*,const char*,const char*,const char*);
extern int strncmp(const char*,const char*,unsigned);
extern char *strcpy(char*,const char*);
extern char *strcat(char*,const char*);
extern int fioOpen(const char*,int);
extern int fioLseek(int,int,int);
extern int fioRead(int,void*,int);
extern int fioClose(int);
extern void *malloc(unsigned);
extern void free(void*);
extern int compare(const void*,const void*);
extern void qsort(void*,unsigned,unsigned,int(*)(const void*,const void*));
extern const char star[],soc[],sfa[],idx[],dat[];
void load_sdd1(void)
{
    char filename[1025], index[1025], data[1025];
    char dir[1025], drive[4], name[1025], ext[1025];

    free_sdd(&Memory);

    path_split(Memory.ROMFilename,drive,dir,name,ext);
    path_make(filename,drive,dir,0,0);

    if (strncmp (Memory.ROMName, star, 10) == 0)
        strcat (filename, soc);
    else
        strcat (filename, sfa);

    strcpy (index, filename);
    strcat (index, idx);
    strcpy (data, filename);
    strcat (data, dat);

    int fs = fioOpen (index, 1);
    int len = 0;
    
    if (fs)
    {
        // Index is stored as a sequence of entries, each entry being
        // 12 bytes consisting of:
        // 4 byte key: (24bit address & 0xfffff * 16) | translated block
        // 4 byte ROM offset
        // 4 byte length
        len = fioLseek (fs, 0, 2); fioLseek (fs, 0, 0);
        Memory.SDD1Index = malloc (len);
        fioRead (fs, Memory.SDD1Index, len);
        fioClose (fs);
        Memory.SDD1Entries = len / 12;
        
        if (!(fs = fioOpen (data, 1)))
        {
            free (Memory.SDD1Index);
            Memory.SDD1Index = 0;
            Memory.SDD1Entries = 0;
        }
        else
        {
            len = fioLseek (fs, 0, 2); fioLseek (fs, 0, 0);
            Memory.SDD1Data = malloc (len);
            fioRead (fs, Memory.SDD1Data, len);
            fioClose (fs);
            
            qsort (Memory.SDD1Index, Memory.SDD1Entries, 12,
                   compare);
        }
    }
}
