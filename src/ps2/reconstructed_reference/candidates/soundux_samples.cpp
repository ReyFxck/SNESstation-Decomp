/* PS2 adaptation of archived Snes9x 1.41 mixer. Reconstructed source
 * candidate, not original PS2 source or a byte-identical implementation.
 * Four store-offset bytes differ in two mono echo paths.
 */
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
#ifdef __DJGPP__
#include <allegro.h>
#undef TRUE
#endif

#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>

#define CLIP16(v) \
	if ((v) < -32768) \
    (v) = -32768; \
	else \
	if ((v) > 32767) \
(v) = 32767

#define CLIP16_latch(v,l) \
	if ((v) < -32768) \
{ (v) = -32768; (l)++; }\
	else \
	if ((v) > 32767) \
{ (v) = 32767; (l)++; }

#define CLIP24(v) \
	if ((v) < -8388608) \
    (v) = -8388608; \
	else \
	if ((v) > 8388607) \
(v) = 8388607

#define CLIP8(v) \
	if ((v) < -128) \
    (v) = -128; \
	else \
	if ((v) > 127) \
(v) = 127

#include "snes9x.h"
#include "soundux.h"
#include "apu.h"
#include "MEMMAP.H"
#include "cpuexec.h"

extern int Echo [24000];
extern int DummyEchoBuffer [SOUND_BUFFER_SIZE];
extern int MixBuffer [SOUND_BUFFER_SIZE];
extern int EchoBuffer [SOUND_BUFFER_SIZE];
extern int FilterTaps [8];
extern unsigned long Z;
extern int Loop [16];

extern long FilterValues[4][2];
extern int NoiseFreq [32];

#undef ABS
#define ABS(a) ((a) < 0 ? -(a) : (a))

#define FIXED_POINT 0x10000UL
#define FIXED_POINT_REMAINDER 0xffffUL
#define FIXED_POINT_SHIFT 16

#define VOL_DIV8  0x8000
#define VOL_DIV16 0x0080
#define ENVX_SHIFT 24

extern "C" void DecodeBlockAsm (int8 *, int16 *, int32 *, int32 *);
extern "C" void DecodeBlockAsm2 (int8 *, int16 *, int32 *, int32 *);

// F is channel's current frequency and M is the 16-bit modulation waveform
// from the previous channel multiplied by the current envelope volume level.
#define PITCH_MOD(F,M) ((F) * ((((unsigned long) (M)) + 0x800000) >> 16) >> 7)
//#define PITCH_MOD(F,M) ((F) * ((((M) & 0x7fffff) >> 14) + 1) >> 8)

#define LAST_SAMPLE 0xffffff
#define JUST_PLAYED_LAST_SAMPLE(c) ((c)->sample_pointer >= LAST_SAMPLE)

STATIC inline uint8 *S9xGetSampleAddress (int sample_number)
{
    uint32 addr = (((APU.DSP[APU_DIR] << 8) + (sample_number << 2)) & 0xffff);
    return (IAPU.RAM + addr);
}


void MixStereo(int); void MixMono(int);
extern short left_samples[],right_samples[];
void S9xMixSamplesO (uint8 *buffer, int sample_count, int byte_offset)
{
    int J;
    int I;
	
    if (so.mute_sound) goto convert;

		memset (MixBuffer, 0, sample_count * sizeof (MixBuffer [0]));
		if (SoundData.echo_enable)
			memset (EchoBuffer, 0, sample_count * sizeof (EchoBuffer [0]));
		
		if (so.stereo)
			MixStereo (sample_count);
		else
			MixMono (sample_count);
    
convert:
    /* Mix and convert waveforms */
    if (so.sixteen_bit)
    {
		int byte_count = sample_count * 2;
		
		// 16-bit sound
		if (so.mute_sound)
		{
            memset (buffer + byte_offset, 0, byte_count);
		}
		else
		{
			int O = byte_offset >> 1;
			if (SoundData.echo_enable && SoundData.echo_buffer_size)
			{
				if (so.stereo)
				{
					// 16-bit stereo sound with echo enabled ...
					if (SoundData.no_filter)
					{
						// ... but no filter defined.
						for (J = 0; J < sample_count; J++)
						{
							int E = Echo [SoundData.echo_ptr];
							
							Echo [SoundData.echo_ptr++] = (E * SoundData.echo_feedback) / 128 +
								EchoBuffer [J];
							
							if (SoundData.echo_ptr >= SoundData.echo_buffer_size)
								SoundData.echo_ptr = 0;
							
							I = (MixBuffer [J] * 
								SoundData.master_volume [J & 1] +
								E * SoundData.echo_volume [J & 1]) / VOL_DIV16;
							
							CLIP16(I);
							((signed short *) buffer)[J + O] = I;
switch(Settings.SoundPlaybackRate) {
case 1: if(J&1){right_samples[((J&0x1fffe)*2)+0]=I;right_samples[((J&0x1fffe)*2)+1]=I;right_samples[((J&0x1fffe)*2)+2]=I;right_samples[((J&0x1fffe)*2)+3]=I;}else{left_samples[((J&0x1fffe)*2)+0]=I;left_samples[((J&0x1fffe)*2)+1]=I;left_samples[((J&0x1fffe)*2)+2]=I;left_samples[((J&0x1fffe)*2)+3]=I;}break;
case 2: if(J&1){right_samples[(J&0x1fffe)+0]=I;right_samples[(J&0x1fffe)+1]=I;}else{left_samples[(J&0x1fffe)+0]=I;left_samples[(J&0x1fffe)+1]=I;}break;
case 3: if(J&1){right_samples[(J>>1)+0]=I;}else{left_samples[(J>>1)+0]=I;}break;
}
						}
					}
					else
					{
						// ... with filter defined.
						for (J = 0; J < sample_count; J++)
						{
							int E = Echo [SoundData.echo_ptr];
							
							Loop [(Z - 0) & 15] = E;
							E =  E                    * FilterTaps [0];
							E += Loop [(Z -  2) & 15] * FilterTaps [1];
							E += Loop [(Z -  4) & 15] * FilterTaps [2];
							E += Loop [(Z -  6) & 15] * FilterTaps [3];
							E += Loop [(Z -  8) & 15] * FilterTaps [4];
							E += Loop [(Z - 10) & 15] * FilterTaps [5];
							E += Loop [(Z - 12) & 15] * FilterTaps [6];
							E += Loop [(Z - 14) & 15] * FilterTaps [7];
							E /= 128;
							Z++;
							
							Echo [SoundData.echo_ptr++] = (E * SoundData.echo_feedback) / 128 +
								EchoBuffer [J];
							
							if (SoundData.echo_ptr >= SoundData.echo_buffer_size)
								SoundData.echo_ptr = 0;
							
							I = (MixBuffer [J] * 
								SoundData.master_volume [J & 1] +
								E * SoundData.echo_volume [J & 1]) / VOL_DIV16;
							
							CLIP16(I);
							((signed short *) buffer)[J + O] = I;
switch(Settings.SoundPlaybackRate) {
case 1: if(J&1){right_samples[((J&0x1fffc))+0]=I;right_samples[((J&0x1fffc))+1]=I;right_samples[((J&0x1fffc))+2]=I;right_samples[((J&0x1fffc))+3]=I;}else{left_samples[((J&0x1fffc))+0]=I;left_samples[((J&0x1fffc))+1]=I;left_samples[((J&0x1fffc))+2]=I;left_samples[((J&0x1fffc))+3]=I;}break;
case 2: if(J&1){right_samples[(J&0x1fffe)+0]=I;right_samples[(J&0x1fffe)+1]=I;}else{left_samples[(J&0x1fffe)+0]=I;left_samples[(J&0x1fffe)+1]=I;}break;
case 3: if(J&1){right_samples[(J>>1)+0]=I;}else{left_samples[(J>>1)+0]=I;}break;
}
						}
					}
				}
				else
				{
					// 16-bit mono sound with echo enabled...
					if (SoundData.no_filter)
					{
						// ... no filter defined
						for (J = 0; J < sample_count; J++)
						{
							int E = Echo [SoundData.echo_ptr];
							
							Echo [SoundData.echo_ptr++] = (E * SoundData.echo_feedback) / 128 +
								EchoBuffer [J];
							
							if (SoundData.echo_ptr >= SoundData.echo_buffer_size)
								SoundData.echo_ptr = 0;
							
							I = (MixBuffer [J] *
								SoundData.master_volume [0] +
								E * SoundData.echo_volume [0]) / VOL_DIV16;
							CLIP16(I);
							((signed short *) buffer)[J + O] = I;
switch(Settings.SoundPlaybackRate) {
case 1: right_samples[J*4+0]=I;right_samples[J*4+1]=I;right_samples[J*4+2]=I;right_samples[J*4+3]=I;left_samples[J*4+0]=I;left_samples[J*4+1]=I;left_samples[J*4+2]=I;left_samples[J*4+3]=I; break;
case 2: right_samples[J*2+0]=I;left_samples[J*2+1]=I;right_samples[J*2+1]=I;left_samples[J*2+0]=I; break;
case 3: right_samples[J]=left_samples[J]=(short)I; break;
}
						}
					}
					else
					{
						// ... with filter defined
						for (J = 0; J < sample_count; J++)
						{
							int E = Echo [SoundData.echo_ptr];
							
							Loop [(Z - 0) & 7] = E;
							E =  E                  * FilterTaps [0];
							E += Loop [(Z - 1) & 7] * FilterTaps [1];
							E += Loop [(Z - 2) & 7] * FilterTaps [2];
							E += Loop [(Z - 3) & 7] * FilterTaps [3];
							E += Loop [(Z - 4) & 7] * FilterTaps [4];
							E += Loop [(Z - 5) & 7] * FilterTaps [5];
							E += Loop [(Z - 6) & 7] * FilterTaps [6];
							E += Loop [(Z - 7) & 7] * FilterTaps [7];
							E /= 128;
							Z++;
							
							Echo [SoundData.echo_ptr++] = (E * SoundData.echo_feedback) / 128 +
								EchoBuffer [J];
							
							if (SoundData.echo_ptr >= SoundData.echo_buffer_size)
								SoundData.echo_ptr = 0;
							
							I = (MixBuffer [J] * SoundData.master_volume [0] +
								E * SoundData.echo_volume [0]) / VOL_DIV16;
							CLIP16(I);
							((signed short *) buffer)[J + O] = I;
switch(Settings.SoundPlaybackRate) {
case 1: right_samples[J*4+0]=I;right_samples[J*4+1]=I;right_samples[J*4+2]=I;right_samples[J*4+3]=I;left_samples[J*4+0]=I;left_samples[J*4+1]=I;left_samples[J*4+2]=I;left_samples[J*4+3]=I; break;
case 2: right_samples[J*2+0]=I;left_samples[J*2+1]=I;right_samples[J*2+1]=I;left_samples[J*2+0]=I; break;
case 3: right_samples[J]=left_samples[J]=(short)I; break;
}
						}
					}
				}
		}
		else
		{
			// 16-bit mono or stereo sound, no echo
			for (J = 0; J < sample_count; J++)
			{
				I = (MixBuffer [J] * 
					SoundData.master_volume [J & 1]) / VOL_DIV16;
				
				CLIP16(I);
				((signed short *) buffer)[J + O] = I;
if(so.stereo){switch(Settings.SoundPlaybackRate) {
case 1: if(J&1){right_samples[((J&0x1fffc))+0]=I;right_samples[((J&0x1fffc))+1]=I;right_samples[((J&0x1fffc))+2]=I;right_samples[((J&0x1fffc))+3]=I;}else{left_samples[((J&0x1fffc))+0]=I;left_samples[((J&0x1fffc))+1]=I;left_samples[((J&0x1fffc))+2]=I;left_samples[((J&0x1fffc))+3]=I;}break;
case 2: if(J&1){right_samples[(J&0x1fffe)+0]=I;right_samples[(J&0x1fffe)+1]=I;}else{left_samples[(J&0x1fffe)+0]=I;left_samples[(J&0x1fffe)+1]=I;}break;
case 3: if(J&1){right_samples[(J>>1)+0]=I;}else{left_samples[(J>>1)+0]=I;}break;
}}else{switch(Settings.SoundPlaybackRate) {
case 1: right_samples[J*4+0]=I;right_samples[J*4+1]=I;right_samples[J*4+2]=I;right_samples[J*4+3]=I;left_samples[J*4+0]=I;left_samples[J*4+1]=I;left_samples[J*4+2]=I;left_samples[J*4+3]=I; break;
case 2: right_samples[J*2+0]=I;left_samples[J*2+0]=I;right_samples[J*2+1]=I;left_samples[J*2+1]=I; break;
case 3: right_samples[J]=I;left_samples[J]=I; break;
}}
			}
		}
	}
    }
    else
    {
		int O = byte_offset;
		
		// 8-bit sound
		if (so.mute_sound)
		{
            memset (buffer + O, 128, sample_count);
		}
		else
#ifdef __sun
			if (so.encoded)
			{
				for (J = 0; J < sample_count; J++)
				{
					I = (MixBuffer [J] * SoundData.master_volume_left) / VOL_DIV16;
					CLIP16(I);
					buffer[J + O] = int2ulaw (I);
				}
			}
			else
#endif
			{
				if (SoundData.echo_enable && SoundData.echo_buffer_size)
				{
					if (so.stereo)
					{
						// 8-bit stereo sound with echo enabled...
						if (SoundData.no_filter)
						{
							// ... but no filter
							for (J = 0; J < sample_count; J++)
							{
								int E = Echo [SoundData.echo_ptr];
								
								Echo [SoundData.echo_ptr++] = (E * SoundData.echo_feedback) / 128 + 
									EchoBuffer [J];
								
								if (SoundData.echo_ptr >= SoundData.echo_buffer_size)
									SoundData.echo_ptr = 0;
								
								I = (MixBuffer [J] * 
									SoundData.master_volume [J & 1] +
									E * SoundData.echo_volume [J & 1]) / VOL_DIV8;
								CLIP8(I);
								buffer [J + O] = I + 128;
							}
						}
						else
						{
							// ... with filter
							for (J = 0; J < sample_count; J++)
							{
								int E = Echo [SoundData.echo_ptr];
								
								Loop [(Z - 0) & 15] = E;
								E =  E                    * FilterTaps [0];
								E += Loop [(Z -  2) & 15] * FilterTaps [1];
								E += Loop [(Z -  4) & 15] * FilterTaps [2];
								E += Loop [(Z -  6) & 15] * FilterTaps [3];
								E += Loop [(Z -  8) & 15] * FilterTaps [4];
								E += Loop [(Z - 10) & 15] * FilterTaps [5];
								E += Loop [(Z - 12) & 15] * FilterTaps [6];
								E += Loop [(Z - 14) & 15] * FilterTaps [7];
								E /= 128;
								Z++;
								
								Echo [SoundData.echo_ptr++] = (E * SoundData.echo_feedback) / 128 + 
									EchoBuffer [J];
								
								if (SoundData.echo_ptr >= SoundData.echo_buffer_size)
									SoundData.echo_ptr = 0;
								
								I = (MixBuffer [J] * 
									SoundData.master_volume [J & 1] +
									E * SoundData.echo_volume [J & 1]) / VOL_DIV8;
								CLIP8(I);
								buffer [J + O] = I + 128;
							}
						}
					}
					else
					{
						// 8-bit mono sound with echo enabled...
						if (SoundData.no_filter)
						{
							// ... but no filter.
							for (J = 0; J < sample_count; J++)
							{
								int E = Echo [SoundData.echo_ptr];
								
								Echo [SoundData.echo_ptr++] = (E * SoundData.echo_feedback) / 128 + 
									EchoBuffer [J];
								
								if (SoundData.echo_ptr >= SoundData.echo_buffer_size)
									SoundData.echo_ptr = 0;
								
								I = (MixBuffer [J] * SoundData.master_volume [0] +
									E * SoundData.echo_volume [0]) / VOL_DIV8;
								CLIP8(I);
								buffer [J + O] = I + 128;
							}
						}
						else
						{
							// ... with filter.
							for (J = 0; J < sample_count; J++)
							{
								int E = Echo [SoundData.echo_ptr];
								
								Loop [(Z - 0) & 7] = E;
								E =  E                  * FilterTaps [0];
								E += Loop [(Z - 1) & 7] * FilterTaps [1];
								E += Loop [(Z - 2) & 7] * FilterTaps [2];
								E += Loop [(Z - 3) & 7] * FilterTaps [3];
								E += Loop [(Z - 4) & 7] * FilterTaps [4];
								E += Loop [(Z - 5) & 7] * FilterTaps [5];
								E += Loop [(Z - 6) & 7] * FilterTaps [6];
								E += Loop [(Z - 7) & 7] * FilterTaps [7];
								E /= 128;
								Z++;
								
								Echo [SoundData.echo_ptr++] = (E * SoundData.echo_feedback) / 128 + 
									EchoBuffer [J];
								
								if (SoundData.echo_ptr >= SoundData.echo_buffer_size)
									SoundData.echo_ptr = 0;
								
								I = (MixBuffer [J] * SoundData.master_volume [0] +
									E * SoundData.echo_volume [0]) / VOL_DIV8;
								CLIP8(I);
								buffer [J + O] = I + 128;
							}
						}
					}
		}
		else
		{
			// 8-bit mono or stereo sound, no echo
			for (J = 0; J < sample_count; J++)
			{
				I = (MixBuffer [J] * 
					SoundData.master_volume [J & 1]) / VOL_DIV8;
				CLIP8(I);
				buffer [J + O] = I + 128;
			}
		}
	}
    }
}

#ifdef __DJGPP
END_OF_FUNCTION(S9xMixSamplesO);
#endif

