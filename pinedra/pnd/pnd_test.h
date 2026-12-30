/* what only the test builds ask for: measuring, scripted keys, dumps. The game that is given out has none of it */
#pragma once
#include <stdlib.h>
#ifdef PRUEBA_AUTO
#define test_env(name) getenv(name)
#else
#define test_env(name) ((char *)0)
#endif
