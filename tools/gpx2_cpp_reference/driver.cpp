// Runs the GPX2 of Tinos, Whitley and Ochoa (https://github.com/rtinos/gpx2) on parents read from stdin.
// Input: n, the n x n distance matrix, the number of cases, then per case the two parents (cities 0 to n - 1).
// Output: one line per case, "RESULT <length of the child> <the child>".
// This driver is part of Pyevolve3; it only calls gpx(), which is compiled from a local clone of that repository.
#include <cstdio>
#include "defs.h"

int main() {
    if (scanf("%d", &n_cities) != 1) return 1;
    W = aloc_matrixi(n_cities, n_cities);
    for (int i = 0; i < n_cities; i++)
        for (int j = 0; j < n_cities; j++)
            if (scanf("%d", &W[i][j]) != 1) return 1;
    int cases;
    if (scanf("%d", &cases) != 1) return 1;
    int *blue = aloc_vectori(n_cities), *red = aloc_vectori(n_cities), *child = aloc_vectori(n_cities);
    for (int t = 0; t < cases; t++) {
        for (int i = 0; i < n_cities; i++) if (scanf("%d", &blue[i]) != 1) return 1;
        for (int i = 0; i < n_cities; i++) if (scanf("%d", &red[i]) != 1) return 1;
        double length = gpx(blue, red, child);
        printf("RESULT %.0f", length);
        for (int i = 0; i < n_cities; i++) printf(" %d", child[i]);
        printf("\n");
    }
    return 0;
}
