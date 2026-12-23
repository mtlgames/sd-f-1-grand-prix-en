; Engine changes for the English text, applied by tools/build.py to the ROM grown to 4 MB. Hook list: docs/re/engine.md.
; Banks: $E0 commentary (pointer table at 0), $E1 tables, $E2 ending sheets, $E3 up LZ blocks that outgrew their place.
; tools/english.py writes the data and defines !Glyphs, !Advances, !Blank, !GpStrips, !Endings (24-bit) and
; !StaffJp, !StaffEn, !EndingRows, !Epilogue (in bank $C2).
asar 1.90
sa1rom

!Task = $93             ; direct page: the running task's variables
!Yield = $00ABC6        ; JML: end this frame's turn
!QueueDma = $00A2B8     ; PEA size, blocks : PHA vram : PEA bank : PHA address : JSL

; ---- commentary box: 2 lines of 128 pixels ----
; $2A,x was the cell to draw next (0-27); it is now the pixel: 0-127 first line, 128-255 second line.
; Work area: the kana tiles $F8-$FA of the font's copy in WRAM, which the commentary no longer draws.
!Tiles = $7F6332        ; the tile being filled and the one after it
!Cell = $7F6372         ; which cell that tile is

org $C27DDE : LDA.l $E00000,x   ; script addresses
org $C27DE3 : LDA.l $E00000,x   ; priority byte
org $C27E67 : LDA.l $E00000,x
org $C27E73 : LDA.l $E00000,x   ; next code
org $C27EAC : LDA.l $E00001,x   ; its arguments
org $C27EBF : LDA.l $E00001,x
org $C27F5A : LDA.l $E00001,x
org $C27F86 : LDA.l $E00001,x
org $C27F9B : LDA.l $E00001,x
org $C2803E : LDA.l $E00001,x
org $C28047 : LDA.l $E00002,x
org $C28081 : LDA.l $E00001,x

org $C27F74 : CMP.w #$0082    ; op 04, new line: from line 1 (129 = exactly full, with the gap after the last letter) to line 2...
org $C27F79 : LDA.w #$0080      ; ...or, already there, clear
org $C27FCB : JMP DrawLetter
org $C280DA : JMP ClearBox
org $C27FC7 : JMP ClearStarted

; the eighth sprite of the box in a race lay on top of the seventh: 16 cells instead of 14
org $C11324 : dw 224

org $C2A800
DrawLetter:                     ; A = code
    LDX.b !Task
    INC.b $24,x
    SEC : SBC.w #$0020
    CMP.w #$0060 : BCC +
    LDA.w #$001F                ; not in the font: ?
+   STA.b $00
    LDA.b $2A,x
    CMP.w #$0100 : BCC +
    JMP $8094                   ; both lines full (the text check refuses such a line)
+   TAY
    LSR #3 : STA.b $02          ; cell
    TYA : AND.w #$007F : BEQ .empty
    LDA.b $02 : CMP.l !Cell : BEQ .ready
    LDY.w #$0000                ; the letter before reached into this cell: its second tile is now the first
    TYX
-   LDA.l !Tiles+32,x : STA.l !Tiles,x
    TYA : STA.l !Tiles+32,x
    INX #2 : CPX.w #32 : BNE -
    BRA .ready
.empty
    LDX.w #62
    LDA.w #$0000
-   STA.l !Tiles,x
    DEX #2 : BPL -
.ready
    LDA.b $02 : STA.l !Cell
    LDX.b !Task                 ; glyph = Glyphs + (offset in the tile * 96 + letter) * 64
    LDA.b $2A,x : AND.w #$0007 : STA.b $04
    ASL : ADC.b $04             ; * 3
    ASL #5                      ; * 96
    ADC.b $00
    ASL #6
    TAX
!i = 0
while !i < 64
    LDA.l !Glyphs+!i,x : ORA.l !Tiles+!i : STA.l !Tiles+!i
    !i #= !i+2
endwhile
    LDX.b $00
    LDA.l !Advances,x : AND.w #$00FF
    LDX.b !Task
    PHA
    CLC : ADC.b $2A,x : STA.b $2A,x
    PLA
    CLC : ADC.b $04             ; does the letter reach into the next cell?
    LDY.w #$0020
    CMP.w #$000A : BCC +        ; the gap alone does not count: after a full line 2 there is no next cell
    LDY.w #$0040
+   PHY                         ; size
    PEA $0001
    LDA.b $02 : ASL #4 : CLC : ADC.b $1E,x
    PHA                         ; the cells of line 2 follow those of line 1 in VRAM
    PEA.w !Tiles>>16
    PEA.w !Tiles&$FFFF
    JSR $81E3                   ; -1: this box is not to be drawn
    CMP.w #$FFFF : BEQ +
    JSL !QueueDma
+   JMP $8094                   ; mouth, end of turn

ClearBox:                       ; its own task: one line a frame (it was one cell a frame)
    LDA.b $10,x
    CMP.w #$0002 : BNE +
    JMP $810F
+   INC.b $10,x
    XBA : CLC : ADC.b $12,x : STA.b $00
    LDA.b $0A,x : TAX           ; the box's own task
    LDA.b $3C,x
    LDX.b !Task
    CMP.w #$FFFF : BEQ +
    PEA $0200 : PEA $0001
    LDA.b $00 : PHA
    PEA.w !Blank>>16
    PEA.w !Blank&$FFFF
    JSL !QueueDma
+   JMP $810B

ClearStarted:                   ; A = the clear's task, $FFFF: none was free (a busy race). The original went on and typed over the old text
    CMP.w #$FFFF : BEQ +
    PEA $7DA6                   ; the box's usual step: waits until the clear is done, then goes on with the script
    JML $00ABB4
+   PEA $7FB0                   ; ask again next frame
    JML $00ABB4

; ---- last staff roll: each driver's thanks as a sheet of 58 tiles over the font's kana ----
; The screen copies 8 rows of the map at $7F:2D00 + $400 * driver (+ $200 for a driver who did not win) to VRAM.
; Those rows hold the same tile numbers for everyone: the sheet that goes with them makes the difference.
EndingSheet:                  ; A = address of the rows; the arguments of !QueueDma for them are on the stack
    SEC : SBC.w #$2D00          ; n * $200 -> n * $740
    STA.b $00
    LSR : STA.b $02             ; n * $100
    LSR #2 : CLC : ADC.b $02    ; n * $140
    ADC.b $00 : ADC.b $00 : ADC.b $00
    STA.b $00
    PEA $0740 : PEA $0001
    PEA $0800                   ; tile $80
    PEA.w !Endings>>16
    LDA.b $00 : PHA
    JSL !QueueDma
    PLA : PLA : PLA : PLA : PLA
    JML !QueueDma

print "C2 end ", pc
assert pc() <= $C2B000          ; from here on: the rolls
; one block from $C2A800 on, without another org: asar does not notice code written over code

org $C25D0A : JSL EndingSheet

; ---- rolls: moved to the commentary's old place ----
org $C24ADC : PEA.w !StaffJp
org $C255BC : PEA.w !StaffEn
org $C255C2 : PEA.w !EndingRows
org $C286EA : PEA.w !Epilogue

; ---- Grand Prix names: 12 ready-made tiles instead of a letter a sprite ----
org $C37C22 : JML GpName

org $C3DDE0
GpName:                         ; X = task, $16,x = which name, $0A = not 0: panel higher up ($02 still holds the flag's tile)
    PEA $0180 : PEA $0001       ; its tiles over sprite tiles $1E0-$1EB (kana), every frame: nothing to keep track of
    PEA $5E00
    PEA.w !GpStrips>>16
    LDA.b $16,x                 ; * 384
    ASL #7 : STA.b $04
    ASL : ADC.b $04
    ADC.w #!GpStrips
    PHA
    JSL !QueueDma
    PLA : PLA : PLA : PLA : PLA
    LDA.w #$00CC : STA.b $08    ; y and x as the original letters
    LDA.w #$0054 : STA.b $06
    LDA.l $0069CA : CMP.w #$0006 : BNE +
    LDA.w #$00A4 : STA.b $08
    LDA.w #$0084 : STA.b $06
+   LDA.b $0A : BEQ +
    LDA.b $08 : CLC : ADC.w #$FFC2 : STA.b $08
+   LDA.w #$01E0 : STA.b $04
-   LDA.b $04 : PHA
    LDA.b $08 : PHA
    LDA.b $06 : PHA
    PEA $BD03
    JSL $028287
    PLA : PLA : PLA : PLA
    LDA.b $06 : CLC : ADC.w #$0008 : STA.b $06
    INC.b $04
    LDA.b $04 : CMP.w #$01EC : BNE -
    JML $C37D05
print "C3 end ", pc
assert pc() <= $C3E000

; ---- the challengers before the World round: their three lists of tile addresses now point into ready-made strips ----
org $C28470 : PEA.w !Challenge>>16

; ---- driver names: codes from $80 up are tile numbers as they are (the strips of tools/names.py) ----
macro direct(address)           ; CMP #$DE : BCC : CLC : ADC #$20 : BRA : CMP #$7F : BCC : CLC : ADC #$E0
org <address>+6 : db $00
org <address>+15 : db $00
endmacro
%direct($C2016E)
%direct($C201CC)
%direct($C23345)
%direct($C233A7)
