CC = arm-none-linux-gnueabihf-gcc
FPS ?= 60
# the engine's folder, the program's name, and the files another version of the engine adds
S ?= src
PROG ?= outrun2
MORE ?=
O ?= $(HOME)/orc_build
K = kos/kernel/arch/dreamcast
CFLAGS = -std=gnu11 -O2 -g -mcpu=cortex-a9 -mfpu=neon -mfloat-abi=hard -marm -fsigned-char -fno-math-errno -fno-strict-aliasing \
	-fcommon -D_GNU_SOURCE -DPND -DFPS_OBJETIVO=$(FPS) -Iw/inc -Iw/pnd -Iw/$(S)/comun -Iw/$(K)/hardware/pvr -w $(EXTRA)
ENGINE = $(addprefix $(S)/demo/,main camara coli meta fin final sp pcarga nombre) \
	$(addprefix $(S)/comun/,$(MORE) gd musica or2_fisica hud sfx voces video menu vmu robot infarto haobj modo_video sprani fsp rksp rival gho mision campeonato vozmis minijuego radio)
KOSC = $(K)/hardware/pvr/pvr_prim $(K)/hardware/pvr/pvr_fog $(K)/hardware/pvr/pvr_mem_core $(K)/util/vmu_pkg
OURS = $(addprefix pnd/,pnd_dev pnd_vr2 host pvr ta snd vmuesc registro pnd_hud film rumble)
OBJS = $(addprefix $(O)/,$(addsuffix .o,$(ENGINE) $(KOSC) $(OURS)))
# the counters of a run (pgo.sh); PGO= without them. They name a file's own functions by the paths of the source and the object:
# all is compiled from inside $(O), the tree as w, and they serve in any folder
$(shell mkdir -p $(O) && ln -sfn $(CURDIR) $(O)/w)
PGO ?= -fprofile-use -fprofile-correction
all: build/$(PROG) $(if $(filter outrun2,$(PROG)),build/ps2make)
# what the installer runs to take from the player's PS2 disc what the converted one lacks
build/ps2make: tools/extras/ps2make.c tools/extras/places.bin tools/extras/TUNED.DAT tools/extras/texts.bin
	@mkdir -p build
	$(CC) -std=gnu11 -O2 -s -mcpu=cortex-a9 -mfpu=neon -mfloat-abi=hard -marm -fsigned-char -fno-strict-aliasing -D_GNU_SOURCE -w -static -o $@ $< -lm
# the same in the game (pnd/pnd_make.h): OURS += tools/extras/ps2make, and
#$(O)/tools/extras/ps2make.o: CFLAGS += -DPS2MAKE_IN_GAME -DPS2MAKE_DATA='"w/tools/extras/"'
$(O)/$(S)/comun/hud.o $(O)/$(S)/comun/menu.o: CFLAGS += -Dpvr_prim=ta_prim
$(O)/pnd/film.o: CFLAGS += -O3 -ffast-math
$(O)/pnd/ta.o: CFLAGS += -O3 -fno-tree-vectorize $(TAO)
$(O)/src/demo/main.o: pnd/VISTAS.DAT pnd/VOICES.DAT pnd/CARLOOK.DAT
$(O)/$(K)/hardware/pvr/pvr_mem_core.o: CFLAGS += -DPND_NO_MALLOC_H
$(O)/%.o: %.c
	@mkdir -p $(dir $@)
	@if [ -n "$(PGO)" ] && [ -f pgo/$*.gcda ]; then cp pgo/$*.gcda $(O)/$*.gcda; fi
	@cd $(O) && $(CC) $(CFLAGS) $(PGO) -MMD -MT $@ -c -o $*.o w/$< && sed -i 's# w/# #g' $*.d || { rm -f $*.d; exit 1; }
build/$(PROG): $(OBJS)
	@mkdir -p build
	$(CC) -static -o $@ $(OBJS) -Wl,--wrap=pvr_scene_finish -Wl,--wrap=pvr_poly_compile -Wl,--wrap=main -lpthread -lm $(LIBS)
	python3 -I pnd/seal.py $@
build/replay: $(OBJS) $(O)/pnd/replay.o
	$(CC) -static -o $@ $^ -Wl,--wrap=pvr_scene_finish -Wl,--wrap=pvr_poly_compile -Wl,--wrap=main -lpthread -lm $(LIBS)
-include $(O)/pnd/replay.d $(OBJS:.o=.d)
