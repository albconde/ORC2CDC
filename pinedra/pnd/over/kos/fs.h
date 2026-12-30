#pragma once
#include <kos_host.h>
#include <fcntl.h>
#define FILEHND_INVALID -1
#define fs_open open
#define fs_read read
#define fs_close close
#define fs_seek lseek
#define fs_total(f) 0
