#!/bin/bash
# inc.sh   inc/: KallistiOS's headers with ours (pnd/over) on top
cd "$(dirname "$0")"; K=kos; A=$K/kernel/arch/dreamcast
rm -rf inc.new; mkdir inc.new
cp -r $A/include/dc inc.new/; mkdir inc.new/kos; cp $K/include/kos/{cdefs.h,regfield.h} inc.new/kos/
find $K/include -name img.h -exec cp {} inc.new/kos/ \;
[ -f inc.new/kos/img.h ] || cp $(find $K -name img.h | head -1) inc.new/kos/
cp $A/hardware/pvr/pvr_internal.h $A/hardware/pvr/pvr_fog_tables.h $A/hardware/pvr/pvr_mem_core.h inc.new/
cp -r pnd/over/* inc.new/
${PY:-python3} - <<'P'
import re
p = 'inc.new/dc/pvr.h'; s = open(p).read()
s, a = re.subn(r'#define pvr_dr_target\(\.\.\.\).*', '#define pvr_dr_target(...) ((void *)pvr_dr_addr)', s)
s, b = re.subn(r'#define pvr_dr_commit\(addr\).*', '#define pvr_dr_commit(addr) (pvr_dr_addr += 32)', s)
assert a == 1 and b == 1
open(p, 'w').write(s)
P
rm -rf inc; mv inc.new inc
