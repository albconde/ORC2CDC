# ORC2CDC on Pinedra GPU: OutRun 2 on the MiSTer

This branch, `pinedra`, builds ArkRetro's OutRun 2 engine for the Dreamcast
([ORC2CDC](https://github.com/ArkRetro/ORC2CDC), Rev 3.9.30) for the MiSTer's ARM, with the
[Pinedra SPEC VR2 core](https://github.com/pinedra-collection/pinedra-gpu-spec-vr2) in place of the Dreamcast's graphics
chip. Nothing is emulated: the engine's C is compiled natively, and the graphics commands it makes go to the core.

The game, the engine and the converter are ArkRetro's work (PORT BY ARKRETRO). ArkRetro said that this port can be published. It has
no connection with SEGA or the other owners of the trademarks.

**There is no game data here.** You need your own PlayStation 2 disc of OutRun 2006: Coast 2 Coast: the European one
(PAL, five languages), SLES-53998, version 1.02. You also need
[ArkRetro's converter](https://www.patreon.com/posts/177994887), which makes the disc image the game reads. Discs made with Rev 3.9.17 to 3.9.30 work (tried with those of 3.9.17,
3.9.21 and 3.9.29, and the last with 3.9.30's header). Older ones have not been tried.
Some files here were worked out from the discs. They hold only numbers, no models, textures or sound: in `pinedra/pnd`,
`VISTAS.DAT`, which pieces of each stage show from each place, `CARLOOK.DAT`, which triangles of the player's car show from
behind it, and `VOICES.DAT`, where the songs and voices are on the disc; in `pinedra/tools/extras`, `places.bin`, where things are
on the disc, `TUNED.DAT`, which vertices the light cars keep, and `texts.bin`, from which places of the discs each language's
texts are put together.

## Install

Pinedra Collection installs it: put the converter's folder (`disc.gdi` with its three tracks) into its install folder and
choose the game. The program needs the Pinedra SPEC VR2 core; core 0.3.0 mends a stop that older ones can have in the middle of
a race. It runs best with the processor at 1000 MHz (Settings, General).

The converted disc lacks some of what the PlayStation 2 game shows and says: the destinations' signs, the START gate,
the rivals' drivers, moving flags and flames, the fifteen tuned cars, 21 endings, the grade at the goal, voices of the
missions and of OUTRUN2SP's menus, a few sounds, what the player's car reflects of each stage, and the right texture on some
surfaces. The game plays without them. To have them, put the image of your
PlayStation 2 disc (`.iso`, any name) into the install folder at the same time: the MiSTer takes them from it, which
takes about three minutes, once. The texts in English, French, German, Italian and Spanish are made then too, and Options has a row for
the texts and one for the voices. The image (1.8 GB) stays on the card, because the game plays its music and voices straight from
it. Without it the game has the converted disc's, in one language. With it, Version on the game's page chooses between the two:
Multilingual, or Dreamcast, the converted disc as it is.

In a race the right stick changes the song, ArkRetro's radio: left and right for the song, up and down for the list. Its name shows
for a moment. The songs that the licence has not unlocked yet are passed over. The D-pad steers, as before.

When the program is updated, nothing is made again: what a new version needs besides is a small file, made at its first start.

To leave the game, choose Quit to Pinedra Collection in MiSTer's menu, or press Select and Start together. Both save first what
the game had not saved yet.

The main menu has no OUTRUNNERS here: on the Dreamcast it starts another program, for another disc.

All of it can be made on a PC instead. On Windows, put the folder `pinedra/tools/extras` beside the
converter's `OutRun2DC.bat` and drop the disc's image on `extras.bat`. Or, with any Python 3 and with the converter's:

    python pinedra/tools/extras/ps2_extras.py PS2.iso OUT                      # EXTRAS.DAT, UVPLACES.DAT, CAMPCARS.DAT, REFLECT.DAT
    programa/python/python.exe languages.py programa PS2.iso OUT en fr de      # LANG_EN.DAT, LANG_FR.DAT, LANG_DE.DAT

The files made go to `games/pinedra/outrun2` on the MiSTer's card.

## Build

On Linux, with make, git, Python 3 and `arm-none-linux-gnueabihf-gcc` (Arm's GNU toolchain 10.2-2020.11, in `PATH` or
unpacked in your home folder):

    bash pinedra/build.sh                                                # pinedra/build/outrun2
    bash pinedra/pack.sh pinedra/build/outrun2 outrun2 VERSION OUTDIR   # the package Pinedra Collection installs

The first build downloads a few files of KallistiOS at a fixed commit (`kos.sh`). With another compiler:
`bash pinedra/build.sh CC=arm-linux-gnueabihf-gcc PGO=` (the profile in `pgo/` only fits the version that made it).

## What is where

ArkRetro's folders are as they were, but for the changes in `comun/` and `demo/`, nearly all under `#ifdef PND`: the
build for the ARM, and corrections against the PlayStation 2 and PC versions. `git diff bc5d49b -- comun demo` shows them.

| `pinedra/` | What |
|---|---|
| `pnd/pnd_dev.c`, `dev.h` | Pinedra's device layer |
| `pnd/pnd_vr2.c`, `machine.h` | From Pinedra's port kit, adapted: the core in place of the PowerVR |
| `pnd/pvr.c` | KallistiOS's PowerVR interface: writes the parameters into the core's memory, two frames in flight |
| `pnd/ta.c` | A filter between the engine and the core, on the second processor. It drops triangles that cover no pixel or are hidden behind large ones, and gives textures without mipmaps a copy that has them |
| `pnd/pnd_hud.c`, `hud_font.h` | The port kit's performance overlay: Alt + Print Screen, or the Collection's setting |
| `pnd/host.c` | KallistiOS's kernel side on Linux: memory map, threads, clocks, vertical blank, disc, controller |
| `pnd/snd.c` | The sound chip as a mixer: 64 channels and 2 streams to `/dev/MrAudio` |
| `pnd/rumble.c` | The pad's vibration, both motors as on the PlayStation 2, through Linux's force feedback. With several pads the one in use shakes. Tested only with a DualSense by Bluetooth |
| `pnd/vmuesc.c` | The memory card, as files. What the game had not saved yet is saved when it is left from MiSTer's menu |
| `pnd/VISTAS.DAT`, `pnd_vis.h` | What shows from each 8 m of 28 of the stages, inside the program: they run faster and look the same. For a disc whose strips are not the ones it was made from, the game uses the disc's own lists |
| `pnd/CARLOOK.DAT`, `pnd_look.h` | The same for the player's 45 cars: the triangles that show from behind. `tools/carlook/` works it out from the player's own discs |
| `pnd/pnd_extra.h` | Reads `EXTRAS.DAT` and the languages, and draws what the engine did not know of |
| `pnd/pnd_react.h` | The hearts, the RIVAL sign and the passenger's gestures of Rev 3.9.28, made from the player's discs where the converted one is older. In ArkRetro's version the hearts come with every car you pass; here only with the rival |
| `pnd/replay.c` | A test tool: draws saved frames again and times the core (`build.sh build/replay`) |
| `pnd/seal.py` | Seals ArkRetro's credit with ArkRetro's own method: the game checks that it is untouched |
| `pgo/` | GCC's profile of one run |
| `prepare.py` | Checks the player's disc image and notes where its data track is |
| `tools/extras/` | Optional: what the converted disc lacks and the languages (`ps2make.c`, which the installer runs on the MiSTer; `ps2_extras.py` and `languages.py` on a PC), from your PlayStation 2 disc. `places.bin`, `TUNED.DAT` and `texts.bin` are only numbers: where things are on the disc, which vertices the light cars keep, and (`texts.bin`, made by `texts.py`) how each language's texts are put together. The pictures with letters come from your disc |
| `tools/camp_cars.py` | Optional: the championships' own cars from your PlayStation 2 disc. Without `CAMPCARS.DAT` they use the ordinary traffic |
| `tools/uv_places.py` | Optional: the texture coordinates that the converter loses, from your PlayStation 2 disc. Without `UVPLACES.DAT` some surfaces show one flat colour, as on the Dreamcast |
| `tools/converter_uv32.patch` | For the converter's `programa/tools` folder: a disc made with it needs no `UVPLACES.DAT` |
| `tools/converter_ta_fork.patch` | For the converter too: the first junction of the reversed time attack courses, which had no road (the game mends it for the discs already made) |
| `tools/vistas/` | Works out `pnd/VISTAS.DAT` from a converted disc: only needed when the converter's strips change |
| `tools/converter_english.patch` | For the converter's `programa/tools` folder: with `OR2_IDIOMA=en` set, the voices are English too |

The program: `PND_SAVES=DIR outrun2 DISC`, `DISC` the image's data track. It ends with status 75 when another core was
loaded, and with 6 when the core stopped answering.

## Known limits

- Tested mostly by an autopilot, on one MiSTer. Not every mode has been played through by hand.
- 640 x 480 at 60 frames a second with the processor at 1000 MHz, with some frames shown twice in the busiest places; fewer at 800 MHz.
- No multiplayer.

## Licences

ORC2CDC is ArkRetro's and has no licence: this port is published with ArkRetro's permission, which is not a permission for
anyone else, and the port adds no licence of its own. `pinedra/licenses/NOTICE.txt` lists the rest: Pinedra's files LGPL 3, the parts of KallistiOS under
the KOS License, the fonts' licences.
