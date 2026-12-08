# PS2 Snes9x sound conversion - exact mnemonic assembly preservation.
# Derived from the separately retained C++ candidate using archived EE GCC
# 3.2.2 assembly output, with the residual instruction schedules explicitly
# authored here. Not the original historical source or a compiler-only C++
# match. Assembled directly; no machine-code or post-assembly byte patches.
# The independent proof covers the full linked .text function extent.
# Canonical source ownership is intentionally unchanged.

# 
#   Snes9x - Portable Super Nintendo Entertainment System (TM) emulator.
#  
#   (c) Copyright 1996 - 2003 Gary Henderson (gary.henderson@ntlworld.com) and
#                             Jerremy Koot (jkoot@snes9x.com)
# 
#   (c) Copyright 2002 - 2003 Matthew Kendora and
#                             Brad Jorsch (anomie@users.sourceforge.net)
#  
# 
#                       
#   C4 x86 assembler and some C emulation code
#   (c) Copyright 2000 - 2003 zsKnight (zsknight@zsnes.com),
#                             _Demo_ (_demo_@zsnes.com), and
#                             Nach (n-a-c-h@users.sourceforge.net)
#                                           
#   C4 C++ code
#   (c) Copyright 2003 Brad Jorsch
# 
#   DSP-1 emulator code
#   (c) Copyright 1998 - 2003 Ivar (ivar@snes9x.com), _Demo_, Gary Henderson,
#                             John Weidman (jweidman@slip.net),
#                             neviksti (neviksti@hotmail.com), and
#                             Kris Bleakley (stinkfish@bigpond.com)
#  
#   DSP-2 emulator code
#   (c) Copyright 2003 Kris Bleakley, John Weidman, neviksti, Matthew Kendora, and
#                      Lord Nightmare (lord_nightmare@users.sourceforge.net
# 
#   OBC1 emulator code
#   (c) Copyright 2001 - 2003 zsKnight, pagefault (pagefault@zsnes.com)
#   Ported from x86 assembler to C by sanmaiwashi
# 
#   SPC7110 and RTC C++ emulator code
#   (c) Copyright 2002 Matthew Kendora with research by
#                      zsKnight, John Weidman, and Dark Force
# 
#   S-RTC C emulator code
#   (c) Copyright 2001 John Weidman
#   
#   Super FX x86 assembler emulator code 
#   (c) Copyright 1998 - 2003 zsKnight, _Demo_, and pagefault 
# 
#   Super FX C emulator code 
#   (c) Copyright 1997 - 1999 Ivar and Gary Henderson.
# 
# 
# 
#  
#   Specific ports contains the works of other authors. See headers in
#   individual files.
#  
#   Snes9x homepage: http://www.snes9x.com
#  
#   Permission to use, copy, modify and distribute Snes9x in both binary and
#   source form, for non-commercial purposes, is hereby granted without fee,
#   providing that this license information and copyright notice appear with
#   all copies and any derived work.
#  
#   This software is provided 'as-is', without any express or implied
#   warranty. In no event shall the authors be held liable for any damages
#   arising from the use of this software.
#  
#   Snes9x is freeware for PERSONAL USE only. Commercial users should
#   seek permission of the copyright holders first. Commercial use includes
#   charging money for Snes9x or software derived from Snes9x.
#  
#   The copyright holders request that bug fixes and improvements to the code
#   should be forwarded to them so everyone can benefit from the modifications
#   in future versions.
#  
#   Super NES and Super Nintendo Entertainment System are trademarks of
#   Nintendo Co., Limited and its subsidiary companies.

	.file	1 "soundux_samples_exact.s"
	.section .mdebug.eabi64
	.previous
	.text
	.align	2
	.globl	S9xMixSamplesO
$LFB1:
	.ent	S9xMixSamplesO
S9xMixSamplesO:
	.frame	$sp,96,$31		# vars= 0, regs= 12/0, args= 0, extra= 0
	.mask	0x801f0000,-16
	.fmask	0x00000000,0
	subu	$sp,$sp,96
$LCFI0:
	lui	$2,%hi(so) # high
	sd	$20,64($sp)
$LCFI1:
	addiu	$20,$2,%lo(so) # low
	#.set	volatile
	lbu	$2,20($20)
	#.set	novolatile
	sd	$19,48($sp)
$LCFI2:
	move	$19,$5
	sd	$17,16($sp)
$LCFI3:
	move	$17,$4
	sd	$16,0($sp)
$LCFI4:
	move	$16,$6
	sd	$31,80($sp)
$LCFI5:
	.set	noreorder
	.set	nomacro
	beq	$2,$0,mix_input_channels
	sd	$18,32($sp)
$LCFI6:
	.set	macro
	.set	reorder

$L3:
	lui	$2,%hi(so) # high
$L229:
	addiu	$5,$2,%lo(so) # low
	#.set	volatile
	lbu	$2,28($5)
	#.set	novolatile
	#nop
	.set	noreorder
	.set	nomacro
	beq	$2,$0,convert_8bit
	lui	$2,%hi(so) # high
	.set	macro
	.set	reorder

	#.set	volatile
	lbu	$2,20($5)
	#.set	novolatile
	#nop
	.set	noreorder
	.set	nomacro
	bne	$2,$0,mute_16bit
	sll	$6,$19,1
	.set	macro
	.set	reorder

	lui	$2,%hi(SoundData) # high
	addiu	$3,$2,%lo(SoundData) # low
	lw	$2,8($3)
	#nop
	.set	noreorder
	.set	nomacro
	beq	$2,$0,convert_16bit_no_echo
	sra	$4,$16,1
	.set	macro
	.set	reorder

	lw	$2,20($3)
	#nop
	beq	$2,$0,convert_16bit_no_echo
	#.set	volatile
	lw	$2,24($5)
	#.set	novolatile
	#nop
	.set	noreorder
	.set	nomacro
	beq	$2,$0,convert_16bit_mono_echo
	lui	$2,%hi(SoundData+1840) # high
	.set	macro
	.set	reorder

	lbu	$2,1840($3)
	#nop
	beq	$2,$0,convert_16bit_stereo_filter
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	sll	$2,$4,1
	addu	$11,$2,$17
$L36:
	lui	$2,%hi(SoundData) # high
	sll	$9,$15,2
	addiu	$8,$2,%lo(SoundData) # low
	lui	$2,%hi(Echo) # high
	lw	$4,16($8)
	addiu	$2,$2,%lo(Echo) # low
	lw	$3,12($8)
	sll	$6,$4,2
	addu	$4,$4,1
	addu	$6,$6,$2
	sw	$4,16($8)
	lw	$10,0($6)
	lui	$2,%hi(EchoBuffer) # high
	addiu	$2,$2,%lo(EchoBuffer) # low
	mult	$3,$10,$3
	addu	$2,$9,$2
	lw	$7,0($2)
	lw	$2,20($8)
	addu	$5,$3,127
	slt	$4,$4,$2
	slt	$2,$3,0
	movn	$3,$5,$2
	sra	$3,$3,7
	addu	$3,$3,$7
	.set	noreorder
	.set	nomacro
	bne	$4,$0,$L18
	sw	$3,0($6)
	.set	macro
	.set	reorder

	sw	$0,16($8)
$L18:
	andi	$7,$15,0x1
	lui	$2,%hi(MixBuffer) # high
	sll	$4,$7,2
	addiu	$2,$2,%lo(MixBuffer) # low
	addu	$4,$4,$8
	addu	$2,$9,$2
	addu	$4,$4,1840
	lw	$2,0($2)
	lw	$3,12($4)
	li	$5,32767			# 0x7fff
	lw	$4,4($4)
	mult	$3,$10,$3
	mult	$6,$2,$4
	addu	$2,$6,$3
	slt	$3,$2,0
	addu	$4,$2,127
	movn	$2,$4,$3
	sra	$6,$2,7
	slt	$3,$6,-32768
	slt	$2,$5,$6
	movn	$6,$5,$2
	xori	$3,$3,0x0
	li	$2,-32768			# 0xffffffffffff8000
	movn	$6,$2,$3
	lui	$2,%hi(Settings+104) # high
	sh	$6,0($11)
	lw	$3,%lo(Settings+104)($2)
	li	$2,2			# 0x2
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L27
	sltu	$2,$3,3
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L35
	li	$2,3			# 0x3
	.set	macro
	.set	reorder

	li	$2,1			# 0x1
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L24
	andi	$2,$7,0x00ff
	.set	macro
	.set	reorder

$L15:
	addu	$15,$15,1
$L230:
	slt	$2,$15,$19
	.set	noreorder
	.set	nomacro
	bne	$2,$0,$L36
	addu	$11,$11,2
	.set	macro
	.set	reorder

return_samples:
	ld	$31,80($sp)
restore_registers:
	ld	$20,64($sp)
	ld	$19,48($sp)
	ld	$18,32($sp)
	ld	$17,16($sp)
	ld	$16,0($sp)
	#nop
	.set	noreorder
	.set	nomacro
	j	$31
	addu	$sp,$sp,96
	.set	macro
	.set	reorder

$L24:
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L25
	li	$3,65536			# 0x10000
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	ori	$3,$3,0xfffe
	addiu	$2,$2,%lo(right_samples) # low
	and	$3,$15,$3
	sll	$3,$3,2
$L213:
	addu	$3,$3,$2
	sh	$6,6($3)
	sh	$6,0($3)
	sh	$6,2($3)
	.set	noreorder
	.set	nomacro
	b	$L15
	sh	$6,4($3)
	.set	macro
	.set	reorder

$L25:
	lui	$2,%hi(left_samples) # high
	ori	$3,$3,0xfffe
	addiu	$2,$2,%lo(left_samples) # low
	and	$3,$15,$3
	.set	noreorder
	.set	nomacro
	b	$L213
	sll	$3,$3,2
	.set	macro
	.set	reorder

$L35:
	.set	noreorder
	.set	nomacro
	bnel	$3,$2,$L230
	addu	$15,$15,1
	.set	macro
	.set	reorder

	andi	$2,$7,0x00ff
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L31
	sra	$3,$15,1
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	sll	$3,$3,1
	addiu	$2,$2,%lo(right_samples) # low
$L211:
	addu	$3,$3,$2
$L212:
	.set	noreorder
	.set	nomacro
	b	$L15
	sh	$6,0($3)
	.set	macro
	.set	reorder

$L31:
	lui	$2,%hi(left_samples) # high
	sll	$3,$3,1
	.set	noreorder
	.set	nomacro
	b	$L211
	addiu	$2,$2,%lo(left_samples) # low
	.set	macro
	.set	reorder

$L27:
	andi	$2,$7,0x00ff
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L28
	li	$3,65536			# 0x10000
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	ori	$3,$3,0xfffe
	addiu	$2,$2,%lo(right_samples) # low
	and	$3,$15,$3
	sll	$3,$3,1
$L214:
	addu	$3,$3,$2
	.set	noreorder
	.set	nomacro
	b	$L212
	sh	$6,2($3)
	.set	macro
	.set	reorder

$L28:
	lui	$2,%hi(left_samples) # high
	ori	$3,$3,0xfffe
	addiu	$2,$2,%lo(left_samples) # low
	and	$3,$15,$3
	.set	noreorder
	.set	nomacro
	b	$L214
	sll	$3,$3,1
	.set	macro
	.set	reorder

convert_16bit_stereo_filter:
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	sll	$2,$4,1
	addu	$17,$2,$17
$L62:
	lui	$2,%hi(SoundData) # high
	lui	$14,%hi(Z) # high
	addiu	$16,$2,%lo(SoundData) # low
	ld	$7,%lo(Z)($14)
	lw	$12,16($16)
	lui	$2,%hi(Echo) # high
	andi	$3,$7,0xf
	addiu	$2,$2,%lo(Echo) # low
	sll	$13,$12,2
	dsll	$3,$3,32
	dsra	$3,$3,32
	addu	$13,$13,$2
	lui	$5,%hi(Loop) # high
	dsubu	$2,$7,2
	addiu	$5,$5,%lo(Loop) # low
	lw	$18,0($13)
	sll	$3,$3,2
	andi	$2,$2,0xf
	addu	$3,$3,$5
	dsll	$2,$2,32
	dsra	$2,$2,32
	sw	$18,0($3)
	sll	$2,$2,2
	lui	$8,%hi(FilterTaps) # high
	addu	$2,$2,$5
	addiu	$6,$8,%lo(FilterTaps) # low
	lw	$4,0($2)
	addu	$12,$12,1
	dsubu	$2,$7,4
	lw	$3,4($6)
	andi	$2,$2,0xf
	lw	$8,%lo(FilterTaps)($8)
	dsll	$2,$2,32
	dsra	$2,$2,32
	mult	$4,$4,$3
	sll	$2,$2,2
	dsubu	$3,$7,6
	addu	$2,$2,$5
	andi	$3,$3,0xf
	lw	$10,0($2)
	dsll	$3,$3,32
	dsra	$3,$3,32
	mult	$2,$18,$8
	lw	$9,8($6)
	sll	$3,$3,2
	lw	$8,16($6)
	addu	$3,$3,$5
	sw	$12,16($16)
	lw	$11,0($3)
	mult	$3,$10,$9
	addu	$18,$2,$4
	lw	$4,12($6)
	dsubu	$2,$7,8
	andi	$2,$2,0xf
	dsll	$2,$2,32
	dsra	$2,$2,32
	addu	$18,$3,$18
	sll	$2,$2,2
	dsubu	$3,$7,10
	addu	$2,$2,$5
	andi	$3,$3,0xf
	lw	$9,0($2)
	dsll	$3,$3,32
	dsra	$3,$3,32
	mult	$2,$11,$4
	sll	$3,$3,2
	addu	$3,$3,$5
	lw	$4,20($6)
	lw	$10,0($3)
	mult	$3,$9,$8
	addu	$18,$2,$18
	mult	$9,$10,$4
	dsubu	$2,$7,12
	lw	$4,12($16)
	andi	$2,$2,0xf
	addu	$18,$3,$18
	dsll	$2,$2,32
	dsra	$2,$2,32
	dsubu	$3,$7,14
	sll	$2,$2,2
	andi	$3,$3,0xf
	addu	$2,$2,$5
	dsll	$3,$3,32
	dsra	$3,$3,32
	lw	$8,0($2)
	sll	$3,$3,2
	lw	$2,24($6)
	addu	$3,$3,$5
	addu	$18,$9,$18
	lw	$3,0($3)
	mult	$5,$8,$2
	lw	$6,28($6)
	lui	$2,%hi(EchoBuffer) # high
	sll	$9,$15,2
	addiu	$2,$2,%lo(EchoBuffer) # low
	daddu	$7,$7,1
	addu	$2,$9,$2
	sd	$7,%lo(Z)($14)
	lw	$8,0($2)
	addu	$18,$5,$18
	mult	$2,$3,$6
	lw	$5,20($16)
	#nop
	slt	$5,$12,$5
	addu	$18,$2,$18
	slt	$3,$18,0
	addu	$2,$18,127
	movz	$2,$18,$3
	sra	$18,$2,7
	mult	$4,$18,$4
	addu	$3,$4,127
	slt	$2,$4,0
	movn	$4,$3,$2
	sra	$4,$4,7
	addu	$4,$4,$8
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L44
	sw	$4,0($13)
	.set	macro
	.set	reorder

	sw	$0,16($16)
$L44:
	andi	$7,$15,0x1
	lui	$2,%hi(MixBuffer) # high
	sll	$4,$7,2
	addiu	$2,$2,%lo(MixBuffer) # low
	addu	$4,$4,$16
	addu	$2,$9,$2
	addu	$4,$4,1840
	lw	$2,0($2)
	lw	$3,12($4)
	li	$5,32767			# 0x7fff
	lw	$4,4($4)
	mult	$3,$18,$3
	mult	$6,$2,$4
	addu	$2,$6,$3
	slt	$3,$2,0
	addu	$4,$2,127
	movn	$2,$4,$3
	sra	$6,$2,7
	slt	$3,$6,-32768
	slt	$2,$5,$6
	movn	$6,$5,$2
	xori	$3,$3,0x0
	li	$2,-32768			# 0xffffffffffff8000
	movn	$6,$2,$3
	lui	$2,%hi(Settings+104) # high
	sh	$6,0($17)
	lw	$3,%lo(Settings+104)($2)
	li	$2,2			# 0x2
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L53
	sltu	$2,$3,3
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L61
	li	$2,3			# 0x3
	.set	macro
	.set	reorder

	li	$2,1			# 0x1
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L50
	andi	$2,$7,0x00ff
	.set	macro
	.set	reorder

$L40:
	addu	$15,$15,1
$L231:
	slt	$2,$15,$19
	.set	noreorder
	.set	nomacro
	bne	$2,$0,$L62
	addu	$17,$17,2
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L50:
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L51
	li	$3,65536			# 0x10000
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	ori	$3,$3,0xfffc
	addiu	$2,$2,%lo(right_samples) # low
	and	$3,$15,$3
	sll	$3,$3,1
$L217:
	addu	$3,$3,$2
	sh	$6,6($3)
	sh	$6,0($3)
	sh	$6,2($3)
	.set	noreorder
	.set	nomacro
	b	$L40
	sh	$6,4($3)
	.set	macro
	.set	reorder

$L51:
	lui	$2,%hi(left_samples) # high
	ori	$3,$3,0xfffc
	addiu	$2,$2,%lo(left_samples) # low
	and	$3,$15,$3
	.set	noreorder
	.set	nomacro
	b	$L217
	sll	$3,$3,1
	.set	macro
	.set	reorder

$L61:
	.set	noreorder
	.set	nomacro
	bnel	$3,$2,$L231
	addu	$15,$15,1
	.set	macro
	.set	reorder

	andi	$2,$7,0x00ff
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L57
	sra	$3,$15,1
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	sll	$3,$3,1
	addiu	$2,$2,%lo(right_samples) # low
$L215:
	addu	$3,$3,$2
$L216:
	.set	noreorder
	.set	nomacro
	b	$L40
	sh	$6,0($3)
	.set	macro
	.set	reorder

$L57:
	lui	$2,%hi(left_samples) # high
	sll	$3,$3,1
	.set	noreorder
	.set	nomacro
	b	$L215
	addiu	$2,$2,%lo(left_samples) # low
	.set	macro
	.set	reorder

$L53:
	andi	$2,$7,0x00ff
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L54
	li	$3,65536			# 0x10000
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	ori	$3,$3,0xfffe
	addiu	$2,$2,%lo(right_samples) # low
	and	$3,$15,$3
	sll	$3,$3,1
$L218:
	addu	$3,$3,$2
	.set	noreorder
	.set	nomacro
	b	$L216
	sh	$6,2($3)
	.set	macro
	.set	reorder

$L54:
	lui	$2,%hi(left_samples) # high
	ori	$3,$3,0xfffe
	addiu	$2,$2,%lo(left_samples) # low
	and	$3,$15,$3
	.set	noreorder
	.set	nomacro
	b	$L218
	sll	$3,$3,1
	.set	macro
	.set	reorder

convert_16bit_mono_echo:
	lbu	$2,%lo(SoundData+1840)($2)
	#nop
	beq	$2,$0,$L64
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	sll	$2,$4,1
	addu	$11,$2,$17
$L82:
	lui	$2,%hi(SoundData) # high
	sll	$9,$15,2
	addiu	$8,$2,%lo(SoundData) # low
	lui	$2,%hi(Echo) # high
	lw	$4,16($8)
	addiu	$2,$2,%lo(Echo) # low
	lw	$3,12($8)
	sll	$6,$4,2
	addu	$4,$4,1
	addu	$6,$6,$2
	sw	$4,16($8)
	lw	$10,0($6)
	lui	$2,%hi(EchoBuffer) # high
	addiu	$2,$2,%lo(EchoBuffer) # low
	mult	$3,$10,$3
	addu	$2,$9,$2
	lw	$7,0($2)
	lw	$2,20($8)
	addu	$5,$3,127
	slt	$4,$4,$2
	slt	$2,$3,0
	movn	$3,$5,$2
	sra	$3,$3,7
	addu	$3,$3,$7
	.set	noreorder
	.set	nomacro
	bne	$4,$0,$L70
	sw	$3,0($6)
	.set	macro
	.set	reorder

	sw	$0,16($8)
$L70:
	lui	$2,%hi(MixBuffer) # high
	lw	$4,1844($8)
	addiu	$2,$2,%lo(MixBuffer) # low
	lw	$3,1852($8)
	addu	$2,$9,$2
	li	$5,32767			# 0x7fff
	lw	$2,0($2)
	mult	$3,$10,$3
	mult	$6,$2,$4
	addu	$2,$6,$3
	slt	$3,$2,0
	addu	$4,$2,127
	movn	$2,$4,$3
	sra	$6,$2,7
	slt	$3,$6,-32768
	slt	$2,$5,$6
	movn	$6,$5,$2
	xori	$3,$3,0x0
	li	$2,-32768			# 0xffffffffffff8000
	movn	$6,$2,$3
	lui	$2,%hi(Settings+104) # high
	sh	$6,0($11)
	lw	$3,%lo(Settings+104)($2)
	li	$2,2			# 0x2
	.set	noreorder
	.set	nomacro
	beq	$3,$2,mono_echo_no_filter_rate2
	sltu	$2,$3,3
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L81
	li	$2,3			# 0x3
	.set	macro
	.set	reorder

	li	$2,1			# 0x1
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L76
	lui	$4,%hi(left_samples) # high
	.set	macro
	.set	reorder

$L67:
	addu	$15,$15,1
$L232:
	slt	$2,$15,$19
	.set	noreorder
	.set	nomacro
	bne	$2,$0,$L82
	addu	$11,$11,2
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L76:
	lui	$3,%hi(right_samples) # high
	sll	$2,$15,3
	addiu	$4,$4,%lo(left_samples) # low
	addiu	$3,$3,%lo(right_samples) # low
	addu	$4,$2,$4
	addu	$2,$2,$3
	sh	$6,6($4)
	sh	$6,6($2)
	sh	$6,0($2)
	sh	$6,2($2)
	sh	$6,4($2)
	sh	$6,0($4)
	sh	$6,2($4)
	.set	noreorder
	.set	nomacro
	b	$L67
	sh	$6,4($4)
	.set	macro
	.set	reorder

$L81:
	.set	noreorder
	.set	nomacro
	bnel	$3,$2,$L232
	addu	$15,$15,1
	.set	macro
	.set	reorder

	lui	$3,%hi(left_samples) # high
	lui	$2,%hi(right_samples) # high
	sll	$4,$15,1
	addiu	$3,$3,%lo(left_samples) # low
	addiu	$2,$2,%lo(right_samples) # low
	addu	$3,$4,$3
	addu	$4,$4,$2
	sh	$6,0($3)
	.set	noreorder
	.set	nomacro
	b	$L67
	sh	$6,0($4)
	.set	macro
	.set	reorder

mono_echo_no_filter_rate2:
	# Preserve left-channel offset 2 first, offset 0 in the delay slot.
	lui	$3,%hi(left_samples) # high
	lui	$2,%hi(right_samples) # high
	addiu	$3,$3,%lo(left_samples) # low
	addiu	$2,$2,%lo(right_samples) # low
	addu	$3,$9,$3
	addu	$2,$9,$2
	sh	$6,2($3)
	sh	$6,2($2)
	sh	$6,0($2)
	.set	noreorder
	.set	nomacro
	b	$L67
	sh	$6,0($3)
	.set	macro
	.set	reorder

$L64:
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	sll	$2,$4,1
	addu	$17,$2,$17
$L102:
	lui	$2,%hi(SoundData) # high
	lui	$14,%hi(Z) # high
	addiu	$16,$2,%lo(SoundData) # low
	ld	$7,%lo(Z)($14)
	lw	$12,16($16)
	lui	$2,%hi(Echo) # high
	andi	$3,$7,0x7
	addiu	$2,$2,%lo(Echo) # low
	sll	$13,$12,2
	dsll	$3,$3,32
	dsra	$3,$3,32
	addu	$13,$13,$2
	lui	$5,%hi(Loop) # high
	dsubu	$2,$7,1
	addiu	$5,$5,%lo(Loop) # low
	lw	$18,0($13)
	sll	$3,$3,2
	andi	$2,$2,0x7
	addu	$3,$3,$5
	dsll	$2,$2,32
	dsra	$2,$2,32
	sw	$18,0($3)
	sll	$2,$2,2
	lui	$8,%hi(FilterTaps) # high
	addu	$2,$2,$5
	addiu	$6,$8,%lo(FilterTaps) # low
	lw	$4,0($2)
	addu	$12,$12,1
	dsubu	$2,$7,2
	lw	$3,4($6)
	andi	$2,$2,0x7
	lw	$8,%lo(FilterTaps)($8)
	dsll	$2,$2,32
	dsra	$2,$2,32
	mult	$4,$4,$3
	sll	$2,$2,2
	dsubu	$3,$7,3
	addu	$2,$2,$5
	andi	$3,$3,0x7
	lw	$10,0($2)
	dsll	$3,$3,32
	dsra	$3,$3,32
	mult	$2,$18,$8
	lw	$9,8($6)
	sll	$3,$3,2
	lw	$8,16($6)
	addu	$3,$3,$5
	sw	$12,16($16)
	lw	$11,0($3)
	mult	$3,$10,$9
	addu	$18,$2,$4
	lw	$4,12($6)
	dsubu	$2,$7,4
	andi	$2,$2,0x7
	dsll	$2,$2,32
	dsra	$2,$2,32
	addu	$18,$3,$18
	sll	$2,$2,2
	dsubu	$3,$7,5
	addu	$2,$2,$5
	andi	$3,$3,0x7
	lw	$9,0($2)
	dsll	$3,$3,32
	dsra	$3,$3,32
	mult	$2,$11,$4
	sll	$3,$3,2
	addu	$3,$3,$5
	lw	$4,20($6)
	lw	$10,0($3)
	mult	$3,$9,$8
	addu	$18,$2,$18
	mult	$9,$10,$4
	dsubu	$2,$7,6
	lw	$4,12($16)
	andi	$2,$2,0x7
	addu	$18,$3,$18
	dsll	$2,$2,32
	dsra	$2,$2,32
	dsubu	$3,$7,7
	sll	$2,$2,2
	andi	$3,$3,0x7
	addu	$2,$2,$5
	dsll	$3,$3,32
	dsra	$3,$3,32
	lw	$8,0($2)
	sll	$3,$3,2
	lw	$2,24($6)
	addu	$3,$3,$5
	addu	$18,$9,$18
	lw	$3,0($3)
	mult	$5,$8,$2
	lw	$6,28($6)
	lui	$2,%hi(EchoBuffer) # high
	sll	$9,$15,2
	addiu	$2,$2,%lo(EchoBuffer) # low
	daddu	$7,$7,1
	addu	$2,$9,$2
	sd	$7,%lo(Z)($14)
	lw	$8,0($2)
	addu	$18,$5,$18
	mult	$2,$3,$6
	lw	$5,20($16)
	#nop
	slt	$5,$12,$5
	addu	$18,$2,$18
	slt	$3,$18,0
	addu	$2,$18,127
	movz	$2,$18,$3
	sra	$18,$2,7
	mult	$4,$18,$4
	addu	$3,$4,127
	slt	$2,$4,0
	movn	$4,$3,$2
	sra	$4,$4,7
	addu	$4,$4,$8
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L90
	sw	$4,0($13)
	.set	macro
	.set	reorder

	sw	$0,16($16)
$L90:
	lui	$2,%hi(MixBuffer) # high
	lw	$4,1844($16)
	addiu	$2,$2,%lo(MixBuffer) # low
	lw	$3,1852($16)
	addu	$2,$9,$2
	li	$5,32767			# 0x7fff
	lw	$2,0($2)
	mult	$3,$18,$3
	mult	$6,$2,$4
	addu	$2,$6,$3
	slt	$3,$2,0
	addu	$4,$2,127
	movn	$2,$4,$3
	sra	$6,$2,7
	slt	$3,$6,-32768
	slt	$2,$5,$6
	movn	$6,$5,$2
	xori	$3,$3,0x0
	li	$2,-32768			# 0xffffffffffff8000
	movn	$6,$2,$3
	lui	$2,%hi(Settings+104) # high
	sh	$6,0($17)
	lw	$3,%lo(Settings+104)($2)
	li	$2,2			# 0x2
	.set	noreorder
	.set	nomacro
	beq	$3,$2,mono_echo_filtered_rate2
	sltu	$2,$3,3
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L101
	li	$2,3			# 0x3
	.set	macro
	.set	reorder

	li	$2,1			# 0x1
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L96
	lui	$4,%hi(left_samples) # high
	.set	macro
	.set	reorder

$L86:
	addu	$15,$15,1
$L233:
	slt	$2,$15,$19
	.set	noreorder
	.set	nomacro
	bne	$2,$0,$L102
	addu	$17,$17,2
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L96:
	lui	$3,%hi(right_samples) # high
	sll	$2,$15,3
	addiu	$4,$4,%lo(left_samples) # low
	addiu	$3,$3,%lo(right_samples) # low
	addu	$4,$2,$4
	addu	$2,$2,$3
	sh	$6,6($4)
	sh	$6,6($2)
	sh	$6,0($2)
	sh	$6,2($2)
	sh	$6,4($2)
	sh	$6,0($4)
	sh	$6,2($4)
	.set	noreorder
	.set	nomacro
	b	$L86
	sh	$6,4($4)
	.set	macro
	.set	reorder

$L101:
	.set	noreorder
	.set	nomacro
	bnel	$3,$2,$L233
	addu	$15,$15,1
	.set	macro
	.set	reorder

	lui	$3,%hi(left_samples) # high
	lui	$2,%hi(right_samples) # high
	sll	$4,$15,1
	addiu	$3,$3,%lo(left_samples) # low
	addiu	$2,$2,%lo(right_samples) # low
	addu	$3,$4,$3
	addu	$4,$4,$2
	sh	$6,0($3)
	.set	noreorder
	.set	nomacro
	b	$L86
	sh	$6,0($4)
	.set	macro
	.set	reorder

mono_echo_filtered_rate2:
	# Preserve the same store schedule for the filtered echo path.
	lui	$3,%hi(left_samples) # high
	lui	$2,%hi(right_samples) # high
	addiu	$3,$3,%lo(left_samples) # low
	addiu	$2,$2,%lo(right_samples) # low
	addu	$3,$9,$3
	addu	$2,$9,$2
	sh	$6,2($3)
	sh	$6,2($2)
	sh	$6,0($2)
	.set	noreorder
	.set	nomacro
	b	$L86
	sh	$6,0($3)
	.set	macro
	.set	reorder

convert_16bit_no_echo:
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	sll	$2,$4,1
	addu	$9,$2,$17
$L134:
	andi	$7,$15,0x1
	lui	$3,%hi(MixBuffer) # high
	lui	$2,%hi(SoundData) # high
	sll	$8,$15,2
	addiu	$2,$2,%lo(SoundData) # low
	sll	$4,$7,2
	addiu	$3,$3,%lo(MixBuffer) # low
	addu	$4,$4,$2
	addu	$3,$8,$3
	li	$5,32767			# 0x7fff
	lw	$2,0($3)
	lw	$3,1844($4)
	#nop
	mult	$2,$2,$3
	slt	$3,$2,0
	addu	$4,$2,127
	movn	$2,$4,$3
	sra	$6,$2,7
	slt	$3,$6,-32768
	slt	$2,$5,$6
	movn	$6,$5,$2
	xori	$3,$3,0x0
	li	$2,-32768			# 0xffffffffffff8000
	movn	$6,$2,$3
	lui	$2,%hi(so) # high
	sh	$6,0($9)
	addiu	$2,$2,%lo(so) # low
	#.set	volatile
	lw	$2,24($2)
	#.set	novolatile
	#nop
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L112
	lui	$2,%hi(Settings+104) # high
	.set	macro
	.set	reorder

	lw	$3,%lo(Settings+104)($2)
	li	$2,2			# 0x2
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L117
	sltu	$2,$3,3
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L125
	li	$2,3			# 0x3
	.set	macro
	.set	reorder

	li	$2,1			# 0x1
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L114
	andi	$2,$7,0x00ff
	.set	macro
	.set	reorder

$L106:
	addu	$15,$15,1
$L234:
	slt	$2,$15,$19
	.set	noreorder
	.set	nomacro
	bne	$2,$0,$L134
	addu	$9,$9,2
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L114:
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L115
	li	$3,65536			# 0x10000
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	ori	$3,$3,0xfffc
	addiu	$2,$2,%lo(right_samples) # low
	and	$3,$15,$3
	sll	$3,$3,1
$L220:
	addu	$3,$3,$2
	sh	$6,6($3)
	sh	$6,0($3)
	sh	$6,2($3)
	.set	noreorder
	.set	nomacro
	b	$L106
	sh	$6,4($3)
	.set	macro
	.set	reorder

$L115:
	lui	$2,%hi(left_samples) # high
	ori	$3,$3,0xfffc
	addiu	$2,$2,%lo(left_samples) # low
	and	$3,$15,$3
	.set	noreorder
	.set	nomacro
	b	$L220
	sll	$3,$3,1
	.set	macro
	.set	reorder

$L125:
	.set	noreorder
	.set	nomacro
	bnel	$3,$2,$L234
	addu	$15,$15,1
	.set	macro
	.set	reorder

	andi	$2,$7,0x00ff
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L121
	sra	$3,$15,1
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	sll	$3,$3,1
	addiu	$2,$2,%lo(right_samples) # low
$L222:
	addu	$3,$3,$2
$L219:
	.set	noreorder
	.set	nomacro
	b	$L106
	sh	$6,0($3)
	.set	macro
	.set	reorder

$L121:
	lui	$2,%hi(left_samples) # high
	sll	$3,$3,1
	.set	noreorder
	.set	nomacro
	b	$L222
	addiu	$2,$2,%lo(left_samples) # low
	.set	macro
	.set	reorder

$L117:
	andi	$2,$7,0x00ff
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L118
	li	$3,65536			# 0x10000
	.set	macro
	.set	reorder

	lui	$2,%hi(right_samples) # high
	ori	$3,$3,0xfffe
	addiu	$2,$2,%lo(right_samples) # low
	and	$3,$15,$3
	sll	$3,$3,1
$L221:
	addu	$3,$3,$2
	.set	noreorder
	.set	nomacro
	b	$L219
	sh	$6,2($3)
	.set	macro
	.set	reorder

$L118:
	lui	$2,%hi(left_samples) # high
	ori	$3,$3,0xfffe
	addiu	$2,$2,%lo(left_samples) # low
	and	$3,$15,$3
	.set	noreorder
	.set	nomacro
	b	$L221
	sll	$3,$3,1
	.set	macro
	.set	reorder

$L112:
	lw	$3,%lo(Settings+104)($2)
	li	$2,2			# 0x2
	.set	noreorder
	.set	nomacro
	beq	$3,$2,$L129
	sltu	$2,$3,3
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L133
	li	$2,3			# 0x3
	.set	macro
	.set	reorder

	li	$2,1			# 0x1
	.set	noreorder
	.set	nomacro
	bnel	$3,$2,$L234
	addu	$15,$15,1
	.set	macro
	.set	reorder

	lui	$4,%hi(left_samples) # high
	lui	$3,%hi(right_samples) # high
	sll	$2,$15,3
	addiu	$4,$4,%lo(left_samples) # low
	addiu	$3,$3,%lo(right_samples) # low
	addu	$4,$2,$4
	addu	$2,$2,$3
	sh	$6,6($4)
	sh	$6,6($2)
	sh	$6,0($2)
	sh	$6,2($2)
	sh	$6,4($2)
	sh	$6,0($4)
	sh	$6,2($4)
	.set	noreorder
	.set	nomacro
	b	$L106
	sh	$6,4($4)
	.set	macro
	.set	reorder

$L133:
	.set	noreorder
	.set	nomacro
	bnel	$3,$2,$L234
	addu	$15,$15,1
	.set	macro
	.set	reorder

	lui	$3,%hi(left_samples) # high
	lui	$2,%hi(right_samples) # high
	sll	$4,$15,1
	addiu	$3,$3,%lo(left_samples) # low
	addiu	$2,$2,%lo(right_samples) # low
	addu	$3,$4,$3
	addu	$4,$4,$2
	sh	$6,0($3)
	.set	noreorder
	.set	nomacro
	b	$L106
	sh	$6,0($4)
	.set	macro
	.set	reorder

$L129:
	lui	$3,%hi(left_samples) # high
	lui	$2,%hi(right_samples) # high
	addiu	$3,$3,%lo(left_samples) # low
	addiu	$2,$2,%lo(right_samples) # low
	addu	$2,$8,$2
	addu	$3,$8,$3
	sh	$6,2($3)
	sh	$6,2($2)
	.set	noreorder
	.set	nomacro
	b	$L219
	sh	$6,0($2)
	.set	macro
	.set	reorder

mute_16bit:
	addu	$4,$17,$16
	move	$5,$0
$L223:
	jal	memset
	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

convert_8bit:
	addiu	$4,$2,%lo(so) # low
	#.set	volatile
	lbu	$2,20($4)
	#.set	novolatile
	#nop
	.set	noreorder
	.set	nomacro
	bne	$2,$0,$L226
	lui	$2,%hi(SoundData) # high
	.set	macro
	.set	reorder

	addiu	$3,$2,%lo(SoundData) # low
	lw	$2,8($3)
	#nop
	beq	$2,$0,$L138
	lw	$2,20($3)
	#nop
	beq	$2,$0,$L138
	#.set	volatile
	lw	$2,24($4)
	#.set	novolatile
	#nop
	.set	noreorder
	.set	nomacro
	beq	$2,$0,$L139
	lui	$2,%hi(SoundData+1840) # high
	.set	macro
	.set	reorder

	lbu	$2,1840($3)
	#nop
	beq	$2,$0,$L140
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	addu	$10,$16,$17
$L151:
	andi	$2,$15,0x1
	lui	$3,%hi(SoundData) # high
	addiu	$9,$3,%lo(SoundData) # low
	sll	$2,$2,2
	lw	$6,16($9)
	addu	$2,$2,$9
	addu	$12,$2,1840
	lw	$3,12($9)
	lui	$2,%hi(Echo) # high
	sll	$7,$6,2
	addiu	$2,$2,%lo(Echo) # low
	sll	$4,$15,2
	addu	$7,$7,$2
	lw	$5,20($9)
	lw	$11,0($7)
	lui	$2,%hi(MixBuffer) # high
	addiu	$2,$2,%lo(MixBuffer) # low
	addu	$6,$6,1
	mult	$3,$11,$3
	addu	$13,$4,$2
	lui	$2,%hi(EchoBuffer) # high
	addu	$15,$15,1
	addiu	$2,$2,%lo(EchoBuffer) # low
	slt	$5,$6,$5
	addu	$4,$4,$2
	slt	$14,$15,$19
	lw	$8,0($4)
	slt	$2,$3,0
	addu	$4,$3,127
	sw	$6,16($9)
	movn	$3,$4,$2
	sra	$3,$3,7
	addu	$3,$3,$8
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L146
	sw	$3,0($7)
	.set	macro
	.set	reorder

	sw	$0,16($9)
$L146:
	lw	$2,0($13)
	lw	$4,4($12)
	lw	$3,12($12)
	mult	$5,$2,$4
	mult	$3,$11,$3
	addu	$2,$5,$3
	addu	$4,$2,32767
	slt	$3,$2,0
	movn	$2,$4,$3
	sra	$6,$2,15
	li	$2,127			# 0x7f
	slt	$3,$6,-128
	slt	$4,$6,128
	movz	$6,$2,$4
	xori	$3,$3,0x0
	li	$2,-128			# 0xffffffffffffff80
	movn	$6,$2,$3
	addu	$2,$6,-128
	sb	$2,0($10)
	.set	noreorder
	.set	nomacro
	bne	$14,$0,$L151
	addu	$10,$10,1
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L140:
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	addu	$17,$16,$17
$L164:
	lui	$2,%hi(SoundData) # high
	lui	$14,%hi(Z) # high
	addiu	$16,$2,%lo(SoundData) # low
	ld	$7,%lo(Z)($14)
	lw	$12,16($16)
	lui	$2,%hi(Echo) # high
	andi	$3,$7,0xf
	addiu	$2,$2,%lo(Echo) # low
	sll	$13,$12,2
	dsll	$3,$3,32
	dsra	$3,$3,32
	addu	$13,$13,$2
	lui	$5,%hi(Loop) # high
	dsubu	$2,$7,2
	addiu	$5,$5,%lo(Loop) # low
	lw	$18,0($13)
	sll	$3,$3,2
	andi	$2,$2,0xf
	addu	$3,$3,$5
	dsll	$2,$2,32
	dsra	$2,$2,32
	sw	$18,0($3)
	sll	$2,$2,2
	lui	$8,%hi(FilterTaps) # high
	addu	$2,$2,$5
	addiu	$6,$8,%lo(FilterTaps) # low
	lw	$4,0($2)
	addu	$12,$12,1
	dsubu	$2,$7,4
	lw	$3,4($6)
	andi	$2,$2,0xf
	lw	$8,%lo(FilterTaps)($8)
	dsll	$2,$2,32
	dsra	$2,$2,32
	mult	$4,$4,$3
	sll	$2,$2,2
	dsubu	$3,$7,6
	addu	$2,$2,$5
	andi	$3,$3,0xf
	lw	$10,0($2)
	dsll	$3,$3,32
	dsra	$3,$3,32
	mult	$2,$18,$8
	lw	$9,8($6)
	sll	$3,$3,2
	lw	$8,16($6)
	addu	$3,$3,$5
	sw	$12,16($16)
	lw	$11,0($3)
	mult	$3,$10,$9
	addu	$18,$2,$4
	lw	$4,12($6)
	dsubu	$2,$7,8
	andi	$2,$2,0xf
	dsll	$2,$2,32
	dsra	$2,$2,32
	addu	$18,$3,$18
	sll	$2,$2,2
	dsubu	$3,$7,10
	addu	$2,$2,$5
	andi	$3,$3,0xf
	lw	$9,0($2)
	dsll	$3,$3,32
	dsra	$3,$3,32
	mult	$2,$11,$4
	sll	$3,$3,2
	addu	$3,$3,$5
	lw	$4,20($6)
	lw	$10,0($3)
	mult	$3,$9,$8
	addu	$18,$2,$18
	mult	$9,$10,$4
	dsubu	$2,$7,12
	lw	$4,12($16)
	andi	$2,$2,0xf
	addu	$18,$3,$18
	dsll	$2,$2,32
	dsra	$2,$2,32
	dsubu	$3,$7,14
	sll	$2,$2,2
	andi	$3,$3,0xf
	addu	$2,$2,$5
	dsll	$3,$3,32
	dsra	$3,$3,32
	lw	$8,0($2)
	sll	$3,$3,2
	lw	$2,24($6)
	addu	$3,$3,$5
	addu	$18,$9,$18
	lw	$3,0($3)
	mult	$5,$8,$2
	lw	$6,28($6)
	lui	$2,%hi(EchoBuffer) # high
	sll	$9,$15,2
	addiu	$2,$2,%lo(EchoBuffer) # low
	daddu	$7,$7,1
	addu	$2,$9,$2
	sd	$7,%lo(Z)($14)
	lw	$8,0($2)
	addu	$18,$5,$18
	mult	$2,$3,$6
	lw	$5,20($16)
	#nop
	slt	$5,$12,$5
	addu	$18,$2,$18
	slt	$3,$18,0
	addu	$2,$18,127
	movz	$2,$18,$3
	sra	$18,$2,7
	mult	$4,$18,$4
	addu	$3,$4,127
	slt	$2,$4,0
	movn	$4,$3,$2
	sra	$4,$4,7
	addu	$4,$4,$8
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L159
	sw	$4,0($13)
	.set	macro
	.set	reorder

	sw	$0,16($16)
$L159:
	andi	$2,$15,0x1
	lui	$3,%hi(MixBuffer) # high
	sll	$2,$2,2
	addiu	$3,$3,%lo(MixBuffer) # low
	addu	$2,$2,$16
	addu	$3,$9,$3
	addu	$2,$2,1840
	lw	$3,0($3)
	lw	$4,12($2)
	addu	$15,$15,1
	lw	$2,4($2)
	slt	$5,$15,$19
	mult	$4,$18,$4
	mult	$6,$3,$2
	addu	$3,$6,$4
	addu	$4,$3,32767
	slt	$2,$3,0
	movn	$3,$4,$2
	li	$2,127			# 0x7f
	sra	$6,$3,15
	slt	$3,$6,-128
	slt	$4,$6,128
	movz	$6,$2,$4
	xori	$3,$3,0x0
	li	$2,-128			# 0xffffffffffffff80
	movn	$6,$2,$3
	addu	$2,$6,-128
	sb	$2,0($17)
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L164
	addu	$17,$17,1
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L139:
	lbu	$2,%lo(SoundData+1840)($2)
	#nop
	beq	$2,$0,$L166
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	addu	$10,$16,$17
$L177:
	lui	$2,%hi(SoundData) # high
	sll	$4,$15,2
	addiu	$9,$2,%lo(SoundData) # low
	addu	$15,$15,1
	lw	$6,16($9)
	lui	$2,%hi(Echo) # high
	addiu	$2,$2,%lo(Echo) # low
	lw	$3,12($9)
	sll	$7,$6,2
	lw	$5,20($9)
	addu	$7,$7,$2
	addu	$6,$6,1
	lw	$11,0($7)
	lui	$2,%hi(MixBuffer) # high
	addiu	$2,$2,%lo(MixBuffer) # low
	slt	$5,$6,$5
	mult	$3,$11,$3
	addu	$12,$4,$2
	lui	$2,%hi(EchoBuffer) # high
	slt	$13,$15,$19
	addiu	$2,$2,%lo(EchoBuffer) # low
	sw	$6,16($9)
	addu	$4,$4,$2
	lw	$8,0($4)
	slt	$2,$3,0
	addu	$4,$3,127
	movn	$3,$4,$2
	sra	$3,$3,7
	addu	$3,$3,$8
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L172
	sw	$3,0($7)
	.set	macro
	.set	reorder

	sw	$0,16($9)
$L172:
	lw	$2,0($12)
	lw	$4,1844($9)
	lw	$3,1852($9)
	mult	$5,$2,$4
	mult	$3,$11,$3
	addu	$2,$5,$3
	addu	$4,$2,32767
	slt	$3,$2,0
	movn	$2,$4,$3
	sra	$6,$2,15
	li	$2,127			# 0x7f
	slt	$3,$6,-128
	slt	$4,$6,128
	movz	$6,$2,$4
	xori	$3,$3,0x0
	li	$2,-128			# 0xffffffffffffff80
	movn	$6,$2,$3
	addu	$2,$6,-128
	sb	$2,0($10)
	.set	noreorder
	.set	nomacro
	bne	$13,$0,$L177
	addu	$10,$10,1
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L166:
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	addu	$17,$16,$17
$L190:
	lui	$2,%hi(SoundData) # high
	lui	$14,%hi(Z) # high
	addiu	$16,$2,%lo(SoundData) # low
	ld	$7,%lo(Z)($14)
	lw	$12,16($16)
	lui	$2,%hi(Echo) # high
	andi	$3,$7,0x7
	addiu	$2,$2,%lo(Echo) # low
	sll	$13,$12,2
	dsll	$3,$3,32
	dsra	$3,$3,32
	addu	$13,$13,$2
	lui	$5,%hi(Loop) # high
	dsubu	$2,$7,1
	addiu	$5,$5,%lo(Loop) # low
	lw	$18,0($13)
	sll	$3,$3,2
	andi	$2,$2,0x7
	addu	$3,$3,$5
	dsll	$2,$2,32
	dsra	$2,$2,32
	sw	$18,0($3)
	sll	$2,$2,2
	lui	$8,%hi(FilterTaps) # high
	addu	$2,$2,$5
	addiu	$6,$8,%lo(FilterTaps) # low
	lw	$4,0($2)
	addu	$12,$12,1
	dsubu	$2,$7,2
	lw	$3,4($6)
	andi	$2,$2,0x7
	lw	$8,%lo(FilterTaps)($8)
	dsll	$2,$2,32
	dsra	$2,$2,32
	mult	$4,$4,$3
	sll	$2,$2,2
	dsubu	$3,$7,3
	addu	$2,$2,$5
	andi	$3,$3,0x7
	lw	$10,0($2)
	dsll	$3,$3,32
	dsra	$3,$3,32
	mult	$2,$18,$8
	lw	$9,8($6)
	sll	$3,$3,2
	lw	$8,16($6)
	addu	$3,$3,$5
	sw	$12,16($16)
	lw	$11,0($3)
	mult	$3,$10,$9
	addu	$18,$2,$4
	lw	$4,12($6)
	dsubu	$2,$7,4
	andi	$2,$2,0x7
	dsll	$2,$2,32
	dsra	$2,$2,32
	addu	$18,$3,$18
	sll	$2,$2,2
	dsubu	$3,$7,5
	addu	$2,$2,$5
	andi	$3,$3,0x7
	lw	$9,0($2)
	dsll	$3,$3,32
	dsra	$3,$3,32
	mult	$2,$11,$4
	sll	$3,$3,2
	addu	$3,$3,$5
	lw	$4,20($6)
	lw	$10,0($3)
	mult	$3,$9,$8
	addu	$18,$2,$18
	mult	$9,$10,$4
	dsubu	$2,$7,6
	lw	$4,12($16)
	andi	$2,$2,0x7
	addu	$18,$3,$18
	dsll	$2,$2,32
	dsra	$2,$2,32
	dsubu	$3,$7,7
	sll	$2,$2,2
	andi	$3,$3,0x7
	addu	$2,$2,$5
	dsll	$3,$3,32
	dsra	$3,$3,32
	lw	$8,0($2)
	sll	$3,$3,2
	lw	$2,24($6)
	addu	$3,$3,$5
	addu	$18,$9,$18
	lw	$3,0($3)
	mult	$5,$8,$2
	lw	$6,28($6)
	lui	$2,%hi(EchoBuffer) # high
	sll	$9,$15,2
	addiu	$2,$2,%lo(EchoBuffer) # low
	daddu	$7,$7,1
	addu	$2,$9,$2
	sd	$7,%lo(Z)($14)
	lw	$8,0($2)
	addu	$18,$5,$18
	mult	$2,$3,$6
	lw	$5,20($16)
	#nop
	slt	$5,$12,$5
	addu	$18,$2,$18
	slt	$3,$18,0
	addu	$2,$18,127
	movz	$2,$18,$3
	sra	$18,$2,7
	mult	$4,$18,$4
	addu	$3,$4,127
	slt	$2,$4,0
	movn	$4,$3,$2
	sra	$4,$4,7
	addu	$4,$4,$8
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L185
	sw	$4,0($13)
	.set	macro
	.set	reorder

	sw	$0,16($16)
$L185:
	lui	$2,%hi(MixBuffer) # high
	lw	$4,1844($16)
	addiu	$2,$2,%lo(MixBuffer) # low
	lw	$3,1852($16)
	addu	$2,$9,$2
	addu	$15,$15,1
	lw	$2,0($2)
	mult	$3,$18,$3
	slt	$5,$15,$19
	mult	$6,$2,$4
	addu	$2,$6,$3
	addu	$4,$2,32767
	slt	$3,$2,0
	movn	$2,$4,$3
	sra	$6,$2,15
	li	$2,127			# 0x7f
	slt	$3,$6,-128
	slt	$4,$6,128
	movz	$6,$2,$4
	xori	$3,$3,0x0
	li	$2,-128			# 0xffffffffffffff80
	movn	$6,$2,$3
	addu	$2,$6,-128
	sb	$2,0($17)
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L190
	addu	$17,$17,1
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L138:
	.set	noreorder
	.set	nomacro
	blez	$19,return_samples
	move	$15,$0
	.set	macro
	.set	reorder

	addu	$7,$16,$17
$L200:
	andi	$3,$15,0x1
	lui	$2,%hi(SoundData) # high
	addiu	$2,$2,%lo(SoundData) # low
	sll	$3,$3,2
	addu	$3,$3,$2
	sll	$4,$15,2
	lui	$2,%hi(MixBuffer) # high
	lw	$3,1844($3)
	addiu	$2,$2,%lo(MixBuffer) # low
	addu	$15,$15,1
	addu	$4,$4,$2
	slt	$5,$15,$19
	lw	$2,0($4)
	#nop
	mult	$2,$2,$3
	addu	$4,$2,32767
	slt	$3,$2,0
	movn	$2,$4,$3
	sra	$6,$2,15
	li	$2,127			# 0x7f
	slt	$3,$6,-128
	slt	$4,$6,128
	movz	$6,$2,$4
	xori	$3,$3,0x0
	li	$2,-128			# 0xffffffffffffff80
	movn	$6,$2,$3
	addu	$2,$6,-128
	sb	$2,0($7)
	.set	noreorder
	.set	nomacro
	bne	$5,$0,$L200
	addu	$7,$7,1
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	restore_registers
	ld	$31,80($sp)
	.set	macro
	.set	reorder

$L226:
	addu	$4,$17,$16
	move	$6,$19
	.set	noreorder
	.set	nomacro
	b	$L223
	li	$5,128			# 0x80
	.set	macro
	.set	reorder

mix_input_channels:
	sll	$18,$5,2
	lui	$4,%hi(MixBuffer) # high
	move	$5,$0
	addiu	$4,$4,%lo(MixBuffer) # low
	.set	noreorder
	.set	nomacro
	jal	memset
	move	$6,$18
	.set	macro
	.set	reorder

	lui	$2,%hi(SoundData+8) # high
	lw	$2,%lo(SoundData+8)($2)
	#nop
	.set	noreorder
	.set	nomacro
	bne	$2,$0,$L227
	lui	$4,%hi(EchoBuffer) # high
	.set	macro
	.set	reorder

$L4:
	#.set	volatile
	lw	$2,24($20)
	#.set	novolatile
	#nop
	beq	$2,$0,$L5
	.set	noreorder
	.set	nomacro
	jal	_Z9MixStereoi
	move	$4,$19
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	$L229
	lui	$2,%hi(so) # high
	.set	macro
	.set	reorder

$L5:
	.set	noreorder
	.set	nomacro
	jal	_Z7MixMonoi
	move	$4,$19
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	b	$L229
	lui	$2,%hi(so) # high
	.set	macro
	.set	reorder

$L227:
	move	$6,$18
	move	$5,$0
	.set	noreorder
	.set	nomacro
	jal	memset
	addiu	$4,$4,%lo(EchoBuffer) # low
	.set	macro
	.set	reorder

	b	$L4
	.end	S9xMixSamplesO
$LFE1:
$Lfe1:
	.size	S9xMixSamplesO,$Lfe1-S9xMixSamplesO
	.data
	.align	2
	.globl	_GLOBAL__F_S9xMixSamplesO
_GLOBAL__F_S9xMixSamplesO:
$Lframe1:
	.4byte	$LECIE1-$LSCIE1
$LSCIE1:
	.4byte	0x0
	.byte	0x1
	.ascii	"zP\000"
	.uleb128 0x1
	.sleb128 4
	.byte	0x40
	.uleb128 0x5
	.byte	0x0
	.4byte	__gxx_personality_v0
	.byte	0xc
	.uleb128 0x1d
	.uleb128 0x0
	.align	2
$LECIE1:
$LSFDE1:
	.4byte	$LEFDE1-$LASFDE1
$LASFDE1:
	.4byte	$LASFDE1-$Lframe1
	.4byte	$LFB1
	.4byte	$LFE1-$LFB1
	.uleb128 0x0
	.byte	0x4
	.4byte	$LCFI0-$LFB1
	.byte	0xe
	.uleb128 0x60
	.byte	0x4
	.4byte	$LCFI1-$LCFI0
	.byte	0x11
	.uleb128 0x14
	.sleb128 -8
	.byte	0x4
	.4byte	$LCFI2-$LCFI1
	.byte	0x11
	.uleb128 0x13
	.sleb128 -12
	.byte	0x4
	.4byte	$LCFI3-$LCFI2
	.byte	0x11
	.uleb128 0x11
	.sleb128 -20
	.byte	0x4
	.4byte	$LCFI4-$LCFI3
	.byte	0x11
	.uleb128 0x10
	.sleb128 -24
	.byte	0x4
	.4byte	$LCFI6-$LCFI4
	.byte	0x11
	.uleb128 0x12
	.sleb128 -16
	.byte	0x11
	.uleb128 0x40
	.sleb128 -4
	.align	2
$LEFDE1:
	.4byte	0x0
	.align	1
	.ident	"GCC: (GNU) 3.2.2"
