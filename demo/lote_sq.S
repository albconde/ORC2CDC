! lote_sq.S (Rev 3.9.27, docs/PARIDAD.md "Mallas por lotes"): las mallas de un lote, enteras delante del plano cercano, a
! la PowerVR por la Store Queue, con todo en registros de la primera a la ultima.
!
!   void lote_sq(const malla_t *const *lm, uint32_t n, lote_t *st);        color de desplazamiento 0
!   void lote_sq_ofs(const malla_t *const *lm, uint32_t n, lote_t *st);    el de st->ofs, uno por vertice
!
! n >= 1 y cada malla con 2 vertices o mas. Los mismos vertices, con las mismas cuentas y en el mismo orden que malla_sq
! (demo/main.c) y la misma cabecera al cambiar de textura. La XMTRX es la del modelo. La direccion de la SQ sigue hacia
! delante en vez de alternar entre 0 y 32: el bit 5 elige la cola igual y el TA admite toda su ventana (8 MB; un lote son
! como mucho 32 mallas x 257 x 32 bytes = 257 KB). Al salir se deja en las dos primeras, como pvr_dr_target.
!
! lote_t: 0 vertices, 4 ofs, 8 cabeceras, 12 remap (o NULL), 16 cabecera sin textura, 20 textura puesta, 24 SQ siguiente
! malla_t: 16 v0, 20 n, 24 tex (32 bytes). vert_t: x y z u v c (24 bytes)
!
! r4 lm, r5 mallas que quedan, r6 vertice, r7 desplazamiento, r8 vertices, r9 ofs del vertice, r10 st, r11 textura, r12 orden de
! vertice, r13 prefetch, r14 SQ + 16, fpul la orden de fin de tira

        .macro  VERTICE con_ofs
        fmov.s  @r6+,fr0
        fmov.s  @r6+,fr1
        fmov.s  @r6+,fr2
        fldi1   fr3
        mov.l   @r6+,r1
        ftrv    xmtrx,fv0
        mov.l   @r6+,r2
        mov.l   @r6+,r3
        .if \con_ofs
        mov.l   @r9+,r7
        .endif
        pref    @r13
        fmul    fr3,fr3
        mov.l   r1,@r14
        mov.l   r2,@(4,r14)
        fsrra   fr3
        mov.l   r3,@(8,r14)
        add     #24,r13
        mov.l   r7,@(12,r14)
        fmul    fr3,fr1
        fmov.s  fr3,@-r14
        fmul    fr3,fr0
        fmov.s  fr1,@-r14
        fmov.s  fr0,@-r14
        .endm

        .macro  LOTE nombre, con_ofs
        .globl  \nombre
        .type   \nombre,@function
        .align  5
\nombre:
        mov.l   r8,@-r15
        mov.l   r9,@-r15
        mov.l   r10,@-r15
        mov.l   r11,@-r15
        mov.l   r12,@-r15
        mov.l   r13,@-r15
        mov.l   r14,@-r15
        mov     r6,r10
        mov     #-16,r0
        mov.l   @r10,r8
        shll16  r0
        mov.l   @(20,r10),r11
        shll8   r0                      ! 0xF0000000: fin de tira
        mov.l   @(24,r10),r14
        lds     r0,fpul
        mov     #-32,r12
        shll16  r12
        shll8   r12                     ! 0xE0000000: vertice
        mov     #0,r7
        add     #16,r14
1:      mov.l   @r4+,r1                 ! ---- una malla
        mov.l   @(24,r1),r2
        cmp/eq  r2,r11
        bf      5f
2:      mov.l   @(16,r1),r6
        mov.l   @(20,r1),r0
        .if \con_ofs
        mov.l   @(4,r10),r9
        mov     r6,r2
        shll2   r2
        add     r2,r9
        .endif
        mov     r6,r2
        shll    r2
        add     r2,r6
        shll2   r6
        shll    r6
        add     r8,r6                   ! vertices + 24 v0
        mov     r6,r13
        add     #84,r13
        add     #-1,r0
        .align  2
3:      VERTICE \con_ofs
        mov.l   r12,@-r14
        dt      r0
        pref    @r14
        bf.s    3b
        add     #48,r14
        VERTICE \con_ofs                ! el ultimo de la tira
        sts     fpul,r1
        mov.l   r1,@-r14
        dt      r5
        pref    @r14
        bf.s    1b
        add     #48,r14
        add     #-16,r14                ! ---- fin: la SQ siguiente, en las dos primeras
        mov     r14,r0
        and     #32,r0
        or      r12,r0
        mov.l   r0,@(24,r10)
        mov.l   r11,@(20,r10)
        mov.l   @r15+,r14
        mov.l   @r15+,r13
        mov.l   @r15+,r12
        mov.l   @r15+,r11
        mov.l   @r15+,r10
        mov.l   @r15+,r9
        rts
        mov.l   @r15+,r8
5:      cmp/pz  r2                      ! ---- otra textura: su cabecera
        bf.s    7f
        mov     r2,r11
        mov.l   @(12,r10),r3
        tst     r3,r3
        bt.s    6f
        mov     r2,r0
        shll2   r0
        mov.l   @(r0,r3),r2
6:      mov.l   @(8,r10),r3
        shll2   r2
        shll2   r2
        shll    r2
        bra     8f
        add     r3,r2
7:      mov.l   @(16,r10),r2
8:      add     #-16,r14
        .irp    d,0,4,8,12,16,20,24,28
        mov.l   @r2+,r3
        mov.l   r3,@(\d,r14)
        .endr
        pref    @r14
        bra     2b
        add     #48,r14
        .size   \nombre,.-\nombre
        .endm

        .text
        LOTE    _lote_sq, 0
        LOTE    _lote_sq_ofs, 1
        .end
