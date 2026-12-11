// Force-included (g++ -include myrand.h) into every file of GA-EAX, so its rand() calls go through my_rand.
#include <stdlib.h>
#include <cstdlib>
extern "C" int my_rand(void);
#define rand my_rand
