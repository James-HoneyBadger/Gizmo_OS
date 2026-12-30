; Gizmo's native W65C02S — ABI 1.0
.include "gizmo.inc"
.section .text,"ax",@progbits
.global _app_start
_app_start:
    clc
    lda #2
    adc #3
    cmp #5
    bne failed
    ldy #0
print:
    lda message,y
    beq done
    tax
    GIZMO_CALL GIZMO_PUTCHAR
    iny
    bra print
done:
    lda #0
    rts
failed:
    lda #1
    rts
message: .asciz "GIZMO IDE PASS: native 65C02 arithmetic!\r\n"
