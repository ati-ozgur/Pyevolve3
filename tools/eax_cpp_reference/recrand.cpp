// my_rand: the C library's rand(), recording the values the crossover draws (compiled without myrand.h).
#include <stdlib.h>
#include <vector>
std::vector<int> g_rec; bool g_on = false;
extern "C" int my_rand(void) { int v = rand(); if (g_on) g_rec.push_back(v); return v; }
