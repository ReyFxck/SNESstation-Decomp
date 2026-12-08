# GS display initialization - exact mnemonic assembly preservation.
# Derived from the separately retained C++ candidate using archived EE GCC
# 3.2.2 assembly output, with the residual instruction schedules explicitly
# authored here. Not the original historical source or a compiler-only C++
# match. Assembled directly; no machine-code or post-assembly byte patches.
# The independent proof covers the full linked .text function extent.
# Canonical source ownership is intentionally unchanged.

	.file	1 "frontend_display_exact.s"
	.section .mdebug.eabi64
	.previous
	.globl	_Unwind_Resume
	.text
	.align	2
	.globl	init_display
$LFB1:
	.ent	init_display
init_display:
	.frame	$sp,128,$31		# vars= 0, regs= 12/0, args= 32, extra= 0
	.mask	0x801f0000,-16
	.fmask	0x00000000,0
	subu	$sp,$sp,128
$LCFI0:
	lui	$2,%hi(state) # high
	sd	$19,80($sp)
$LCFI1:
	move	$19,$4
	sd	$18,64($sp)
$LCFI2:
	move	$18,$7
	sd	$16,32($sp)
$LCFI3:
	move	$16,$5
	sd	$31,112($sp)
$LCFI4:
	sd	$20,96($sp)
$LCFI5:
	sd	$17,48($sp)
$LCFI6:
	lw	$3,%lo(state)($2)
	#nop
	.set	noreorder
	.set	nomacro
	beq	$3,$0,create_driver
	addiu	$2,$2,%lo(state) # low
	.set	macro
	.set	reorder

display_initialized:
	lui	$2,%hi(mode_value) # high
	li	$12,2			# 0x2
	sw	$18,%lo(mode_value)($2)
	lui	$2,%hi(width_value) # high
	sw	$19,%lo(width_value)($2)
	lui	$2,%hi(height_value) # high
	.set	noreorder
	.set	nomacro
	beq	$18,$12,ntsc_config
	sw	$16,%lo(height_value)($2)
	.set	macro
	.set	reorder

	li	$2,3			# 0x3
	.set	noreorder
	.set	nomacro
	beq	$18,$2,pal_config
	slt	$2,$16,257
	.set	macro
	.set	reorder

	lui	$16,%hi(state) # high
initialize_graphics_and_font:
$LEHB0:
	.set	noreorder
	.set	nomacro
	jal	_ZN6Driver5setupEv
	lw	$4,%lo(state)($16)
	.set	macro
	.set	reorder

	#nop
	lw	$4,%lo(state)($16)
	.set	noreorder
	.set	nomacro
	jal	_ZN6Driver5clearEi
	move	$5,$0
	.set	macro
	.set	reorder

	lw	$4,%lo(state)($16)
	.set	noreorder
	.set	nomacro
	jal	_ZN6Driver5alphaEi
	move	$5,$0
	.set	macro
	.set	reorder

	lw	$4,%lo(state)($16)
	.set	noreorder
	.set	nomacro
	jal	_ZN6Driver5ztestEi
	li	$5,1			# 0x1
	.set	macro
	.set	reorder

	move	$8,$0
	lw	$3,%lo(state)($16)
	lui	$2,%hi(font_img) # high
	lui	$4,%hi(font) # high
	lw	$5,%lo(font_img)($2)
	sw	$3,%lo(font)($4)
	move	$9,$0
	li	$6,3932160			# 0x3c0000
	addiu	$4,$4,%lo(font) # low
	.set	noreorder
	.set	nomacro
	jal	_ZN4Font6uploadEP5Imagejiii
	lw	$7,4($5)
	.set	macro
	.set	reorder

	.set	noreorder
	.set	nomacro
	jal	_ZN6Driver4syncEv
	lw	$4,%lo(state)($16)
	.set	macro
	.set	reorder

	ld	$16,32($sp)
	ld	$31,112($sp)
	ld	$20,96($sp)
	ld	$19,80($sp)
	ld	$18,64($sp)
	ld	$17,48($sp)
	#nop
	.set	noreorder
	.set	nomacro
	j	$31
	addu	$sp,$sp,128
	.set	macro
	.set	reorder

pal_config:
	# PAL argument-register setup precedes outgoing stack stores.
	.set	noreorder
	.set	nomacro
	bne	$2,$0,pal_progressive
	lui	$2,%hi(config) # high
	.set	macro
	.set	reorder

	lui	$3,%hi(state) # high
	addiu	$2,$2,%lo(config) # low
	lw	$4,%lo(state)($3)
	lw	$8,28($2)
	move	$5,$19
	lw	$7,24($2)
	move	$6,$16
	li	$2,1			# 0x1
	move	$9,$0
	li	$10,5			# 0x5
	li	$11,3			# 0x3
	sw	$2,8($sp)
	sw	$12,16($sp)
set_interlaced:
	sw	$2,0($sp)
call_display_mode:
	.set	noreorder
	.set	nomacro
	jal	_ZN6Driver4modeEiiiiiiiiii
	lui	$16,%hi(state) # high
	.set	macro
	.set	reorder

	b	initialize_graphics_and_font
pal_progressive:
	lui	$3,%hi(state) # high
	addiu	$2,$2,%lo(config) # low
	lw	$4,%lo(state)($3)
	lw	$8,28($2)
	move	$5,$19
	lw	$7,24($2)
	move	$6,$16
	li	$2,1			# 0x1
	move	$9,$0
	li	$10,5			# 0x5
	li	$11,3			# 0x3
	sw	$2,8($sp)
	sw	$12,16($sp)
set_progressive:
	.set	noreorder
	.set	nomacro
	b	call_display_mode
	sw	$0,0($sp)
	.set	macro
	.set	reorder

ntsc_config:
	# NTSC stack stores precede argument-register setup.
	slt	$2,$16,257
	.set	noreorder
	.set	nomacro
	bne	$2,$0,ntsc_progressive
	lui	$2,%hi(config) # high
	.set	macro
	.set	reorder

	lui	$3,%hi(state) # high
	addiu	$2,$2,%lo(config) # low
	lw	$4,%lo(state)($3)
	lw	$8,20($2)
	move	$5,$19
	lw	$7,16($2)
	move	$6,$16
	li	$2,1			# 0x1
	sw	$18,16($sp)
	sw	$2,8($sp)
	move	$9,$0
	li	$10,5			# 0x5
	.set	noreorder
	.set	nomacro
	b	set_interlaced
	li	$11,2			# 0x2
	.set	macro
	.set	reorder

ntsc_progressive:
	lui	$3,%hi(state) # high
	addiu	$2,$2,%lo(config) # low
	lw	$4,%lo(state)($3)
	lw	$8,20($2)
	move	$5,$19
	lw	$7,16($2)
	move	$6,$16
	li	$2,1			# 0x1
	sw	$18,16($sp)
	sw	$2,8($sp)
	move	$9,$0
	li	$10,5			# 0x5
	.set	noreorder
	.set	nomacro
	b	set_progressive
	li	$11,2			# 0x2
	.set	macro
	.set	reorder

create_driver:
	li	$4,116			# 0x74
	.set	noreorder
	.set	nomacro
	jal	_Znwj
	move	$20,$2
	.set	macro
	.set	reorder

$LEHE0:
	move	$17,$2
$LEHB1:
	.set	noreorder
	.set	nomacro
	jal	_ZN6DriverC1Ev
	move	$4,$2
	.set	macro
	.set	reorder

$LEHE1:
	.set	noreorder
	.set	nomacro
	b	display_initialized
	sw	$17,0($20)
	.set	macro
	.set	reorder

constructor_cleanup:
	move	$16,$4
	.set	noreorder
	.set	nomacro
	jal	_ZdlPv
	move	$4,$17
	.set	macro
	.set	reorder

$LEHB2:
	.set	noreorder
	.set	nomacro
	jal	_Unwind_Resume
	move	$4,$16
	.set	macro
	.set	reorder

$LEHE2:
	.end	init_display
$LFE1:
$Lfe1:
	.size	init_display,$Lfe1-init_display
	.section	.gcc_except_table,"aw",@progbits
$LLSDA1:
	.byte	0xff
	.byte	0xff
	.byte	0x1
	.uleb128 $LLSDACSE1-$LLSDACSB1
$LLSDACSB1:
	.uleb128 $LEHB0-$LFB1
	.uleb128 $LEHE0-$LEHB0
	.uleb128 0x0
	.uleb128 0x0
	.uleb128 $LEHB1-$LFB1
	.uleb128 $LEHE1-$LEHB1
	.uleb128 constructor_cleanup-$LFB1
	.uleb128 0x0
	.uleb128 $LEHB2-$LFB1
	.uleb128 $LEHE2-$LEHB2
	.uleb128 0x0
	.uleb128 0x0
$LLSDACSE1:
	.text
	.data
	.align	2
	.globl	_GLOBAL__F_init_display
_GLOBAL__F_init_display:
$Lframe1:
	.4byte	$LECIE1-$LSCIE1
$LSCIE1:
	.4byte	0x0
	.byte	0x1
	.ascii	"zPL\000"
	.uleb128 0x1
	.sleb128 4
	.byte	0x40
	.uleb128 0x6
	.byte	0x0
	.4byte	__gxx_personality_v0
	.byte	0x0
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
	.uleb128 0x4
	.4byte	$LLSDA1
	.byte	0x4
	.4byte	$LCFI0-$LFB1
	.byte	0xe
	.uleb128 0x80
	.byte	0x4
	.4byte	$LCFI1-$LCFI0
	.byte	0x11
	.uleb128 0x13
	.sleb128 -12
	.byte	0x4
	.4byte	$LCFI2-$LCFI1
	.byte	0x11
	.uleb128 0x12
	.sleb128 -16
	.byte	0x4
	.4byte	$LCFI3-$LCFI2
	.byte	0x11
	.uleb128 0x10
	.sleb128 -24
	.byte	0x4
	.4byte	$LCFI6-$LCFI3
	.byte	0x11
	.uleb128 0x11
	.sleb128 -20
	.byte	0x11
	.uleb128 0x14
	.sleb128 -8
	.byte	0x11
	.uleb128 0x40
	.sleb128 -4
	.align	2
$LEFDE1:
	.4byte	0x0
	.align	1
	.ident	"GCC: (GNU) 3.2.2"
