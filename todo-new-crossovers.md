# New crossovers to-do

Permutation crossovers from the literature that Pyevolve3 does not implement yet.
For each one, follow the usual process: get the original paper (ask for the PDF if it cannot be downloaded), implement it as the paper describes, add it to `CROSSOVERS` in `pyevolve/planning/tsp_helper.py` (and to `DISTANCE_AWARE_CROSSOVERS` if it needs distances), to the golden file, to `PERMUTATION_CROSSOVERS` in `tests/test_permutation_invariants.py`, add a page `docs/source/crossovers/<name>.qmd` and literature tests for the paper's worked examples.

## From Ismkhan and Zamanifar (2013)

Ismkhan and Zamanifar, "Study of Some Recent Crossovers Effects on Speed and Accuracy of Genetic Algorithm, Using Symmetric Travelling Salesman Problem", *International Journal of Computer Applications* 80(6), 1-6, 2013 ([arXiv:1504.02590](https://arxiv.org/abs/1504.02590), `recentcrossovers` in `docs/source/references.bib`) compares nine crossovers on eil51, eil76 and kroA100.
PMX, EPMX and VGX (`GX` with `gx_very_greedy`) are implemented; these are not.

### Suggested first

- **DPX (distance preserving crossover)**, Freisleben and Merz, "A Genetic Local Search Algorithm for Solving Symmetric and Asymmetric Traveling Salesman Problems", IEEE ICEC 1996, pp. 616-621, and "New Genetic Local Search Operators for the Traveling Salesman Problem", PPSN IV, 1996, pp. 890-900.
  It keeps the edges both parents share and reconnects the fragments greedily; in the original, edges that are in only one parent are forbidden, so the child is as far from each parent as the parents are from each other.
  It was designed for a GA with local search (the paper's runs use 2-opt/3-opt after every crossover).
  Needs distances.
  The most distinctive addition: nothing in Pyevolve3 works like it.
- **GSX-2 (improved greedy subtour crossover)**, the GSX family of Takeda, Yamada, Sugawara, Yoshihara and Abe (GSX-0, GSX-1, GSX-2; the paper's references [6]-[9]).
  Non-heuristic, no distances: from a random city it grows a sub-tour to the right in one parent and to the left in the other until it meets a city already in the child; GSX-0 fills the rest randomly, GSX-1 in the order of a parent (which can give repeated tours), and GSX-2 chooses the direction by looking at the neighbours of the first city.
  It was the fastest crossover in the paper's runs after DPX.
  The original GSX-2 paper is needed for the details of filling the remaining cities.

### Other versions of GX

The "Other versions" table of `docs/source/crossovers/gx.qmd` lists them as not implemented.
All look at the four neighbours of the current city (both neighbours in both parents) and differ in what happens when the nearest, or all four, are already in the child; they would be options of `GX`, like `gx_very_greedy`, not new crossovers.

- **GX [2]**, Grefenstette, Gopal, Rosmaita and Van Gucht 1985 as this paper reads it: the nearest of the four neighbours; if it is already placed, a random unvisited city.
  Very poor in the paper's runs (68 % to 121 % above the optimum).
- **GX [3][4]**, Liepins, Hilliard, Palmer and Morrow 1987; Suh and Van Gucht 1987: the four neighbours, nearest first; all four placed: a random unvisited city.
- **GX [5]**, Jog, Suh and Van Gucht 1989: as [3][4], but all four placed: the nearest of 20 random unvisited cities.
  Among the best in the paper's runs.

### UHX (unnamed heuristic crossover)

Vahdati, Yaghoubi, Poostchi and Naghibi, "A New Approach to Solve Traveling Salesman Problem Using Genetic Algorithm Based on Heuristic Crossover and Mutation Operator", SoCPaR 2009, pp. 112-116 (named UHX by Ismkhan and Zamanifar).
It looks like four-neighbour GX but is not: it keeps four pointers (left and right in each parent), takes the nearest unplaced pointed city, and only the pointer whose city was taken moves on in its direction.
Ismkhan and Zamanifar only summarize it; read Vahdati et al. before implementing.

## From Sharma, Chaudhary, Rathour and Mishra (2024)

Sharma, Chaudhary, Rathour and Mishra, "Modified Genetic Algorithm with Novel Crossover and Mutation Operator for Travelling Salesman Problem", *Sigma Journal of Engineering and Natural Sciences* 42(6), 1876-1883, 2024 (`sharma2024` in `docs/source/references.bib`); its IPMX is implemented as PMX with `pmx_sorted_segment`, and CX2, which it reviews, as `CX2`.

- **CX2**, their reference [38], Hussain et al. 2017: implemented (`CX2`, `docs/source/crossovers/cx2.qmd`).
- **Linear mutation** (a mutation, not a crossover): every city `x` becomes `x + 1`, the largest becoming the smallest (`(x + 1) % n` with cities from 0); it renumbers every city, so the child is an unrelated tour, and n applications give the parent back.
  Their example `2 3 5 6 1 4 7 8` → `3 4 6 7 2 5 8 1` is printed as `3 4 6 7 2 5 78 1`.
  Doubtful as a mutation; add only if wanted for completeness.

## From Pulat and Deveci Kocakoç (2019)

Pulat and Deveci Kocakoç, "Gezgin Satıcı Probleminin Genetik Algoritmalar Kullanarak Çözümünde Çaprazlama Operatörlerinin Örnek Olaylar Bazlı İncelenmesi" (Investigation of crossover operators using genetic algorithms in the solution of the traveling salesman problem based on case studies), *İzmir İktisat Dergisi* 34(2), 225-243, 2019, doi [10.24988/ije.2019342825](https://doi.org/10.24988/ije.2019342825) ([PDF](https://dergipark.org.tr/en/download/article-file/814228)).
Its Tables 2-5 list, per crossover (rows) and TSPLIB instance or number of random cities (columns), the studies that used it, as numbers into Table 6, the numbered bibliography.
The tables are partial; the full table was an Excel file behind <https://tinyurl.com/y8z5vezt>, which Dropbox reports as deleted (December 2026).

Already implemented: OX and OX1 (`OX`), OX2 (Davis) (`OX2`), PBX (`POS`), PMX, CX, ERX and EDGE-2 (`ERX`, the enhanced edge recombination), greedy crossover (`GX`), improved GX (`IGX`), SCX and EPMX (Table 6's "Tao, Z. (2008)" is the paper cited as `zhou2008`).

### Crossovers in Tables 2-5 that are not implemented

- **Inver-over**, [22] Tao and Michalewicz 1998: inverts a segment of one tour, guided by a randomly chosen other tour; more an inversion operator than a two-parent crossover.
- **GSX**, [20] Li and Zhang 2007 and [26] Sengoku and Yoshihara 1998; the GSX-1 row has no studies in the partial table.
  See GSX-2 above.
- **CS1, CE1, CS2, CE2, PC1**, [9] Allaoua and Brahim 2015, "A Mono Crossover Genetic Algorithm for TSP": five variants from one paper; "mono" suggests a single parent; the abbreviations are not explained in the survey.
- **MCX and SX**, [1] Majumdar and Bhunia 2011 (asymmetric TSP with imprecise travel times); the abbreviations are not explained in the survey.
- **Modified OX**, [1], [6], [10] and [40]: probably different operators under one name; [10] is Gopal et al. 2015, "Enhanced Order Crossover for Permutation Problems", and [40] Ray et al. 2005, likely their modified order crossover.
  `OX6` comes from [49] Rani and Kumar 2014, which the tables list under OX and PMX, not under modified OX.
- **Modified order crossover**, [43] Elhaddad and Gannous 2012.
- **Crossover & clean up**, [13] Mitchell, O'Donoghue and Trenaman 2000.

### Table 6 references to investigate

Every reference of Table 6, to check for crossover operators to add; the details are from the survey's bibliography (KAYNAKÇA) and are not checked against the sources.
"Implemented" and "above" mark the ones already covered; a note marks those whose titles suggest selection, mutation or a survey rather than a crossover.

| # | reference | status |
|---|---|---|
| 1 | Majumdar and Bhunia (2011), "Genetic Algorithm for Asymmetric Traveling Salesman Problem with Imprecise Travel Times", *Journal of Computational and Applied Mathematics* 235(9), 3063-3078 | investigate: MCX, SX, modified OX |
| 2 | Larrañaga, Kuijpers, Murga, Inza and Dizdarevic (1999), "Genetic Algorithms for the Travelling Salesman Problem: A Review of Representations and Operators", *Artificial Intelligence Review* 13(2), 129-170 | cited (`larranaga1999`); review, check for operators not yet implemented |
| 3 | Javidi, Fard and Jampour (2015), "Research in Random Parameters of Genetic Algorithm and Its Application on TSP and Optimization Problems", *Walailak Journal of Science and Technology* 12(1), 27-34 | investigate |
| 4 | Ismkhan and Zamanifar (2012), "Developing Improved Greedy Crossover to Solve Symmetric Traveling Salesman Problem", *International Journal of Computer Science Issues* 9(4), 121-126 | implemented (`IGX`, `ismkhan2012`) |
| 5 | Ahmed (2010), "Genetic Algorithm for the Traveling Salesman Problem using Sequential Constructive Crossover Operator", *International Journal of Biometrics & Bioinformatics* 3(6), 96-105 | implemented (`SCX`, `ahmed2010`) |
| 6 | Naveen Kumar, Karambir and Rajiv Kumar (2012), "A Comparative Analysis of PMX, CX and OX Crossover Operators for Solving Travelling Salesman Problem", *International Journal of Latest Research in Science and Technology* 1(2), 98-101 | investigate: modified OX |
| 7 | Deep and Mebrahtu (2011), "Combined Mutation Operators of Genetic Algorithm for the Travelling Salesman Problem", *International Journal of Combinatorial Optimization Problems and Informatics* 2(3), 1-23 | investigate; title suggests mutation (the OX6 page mentions their OX2 and OX3) |
| 8 | Ray, Bandyopadhyay and Pal (2004), "New Operators of Genetic Algorithms for Traveling Salesman Problem", ICPR 2004, (2), 497-500 | investigate |
| 9 | Allaoua and Brahim (2015), "A Mono Crossover Genetic Algorithm for TSP", *Global Journal on Technology* 7 (INSODE-2014) | investigate: CS1, CE1, CS2, CE2, PC1 |
| 10 | Gopal, Kumar, Jawa and Kumar (2015), "Enhanced Order Crossover for Permutation Problems", *International Journal of Innovative Research in Science, Engineering and Technology* 4(2), 151-157 | investigate: modified (enhanced) OX |
| 11 | Ghoseiri and Sarhadi (2007), "A 2opt-DPX Genetic Local Search for Solving Symmetric Traveling Salesman Problem", IEEM 2007, 903-906 | investigate; DPX is above |
| 12 | Mathias and Whitley (1992), "Genetic Operators, the Fitness Landscape and the Traveling Salesman Problem", PPSN II, 219-228 | investigate |
| 13 | Mitchell, O'Donoghue and Trenaman (2000), "A New Operator for Efficient Evolutionary Solutions to the Travelling Salesman Problem", Applied Informatics, 771-774 | investigate: crossover & clean up |
| 14 | Martinovic and Bajer (2011), "Impact of Double Operators on the Performance of a Genetic Algorithm for Solving the Traveling Salesman Problem", SEMCCO 2011, 290-298 | investigate |
| 15 | Freisleben and Merz (1996), "New Genetic Local Search Operators for the Traveling Salesman Problem", PPSN IV, 890-899 | above (DPX) |
| 16 | Katayama, Hirabayashi and Narihisa (1999), "Performance Analysis for Crossover Operators of Genetic Algorithm", *Systems and Computers in Japan* 30(2), 20-30 | investigate |
| 17 | Starkweather, McDaniel, Mathias, Whitley and Whitley (1991), "A Comparison of Genetic Sequencing Operators", ICGA, 69-76 | cited (`starkweather1991`); OX, OX2, POS, CX, ERX implemented |
| 18 | Maekawa, Mori, Tamaki, Kita and Nishikawa (1997), "A Genetic Solution for the Traveling Salesman Problem by means of a Thermodynamical Selection Rule", *Transactions of the Society of Instrument and Control Engineers* 33(9), 939-946 | investigate; title suggests selection |
| 19 | Tang and Leung (1994), "A Modified Edge Recombination Operator for the Travelling Salesman Problem", PPSN III, 180-188 | investigate: modified edge recombination |
| 20 | Li and Zhang (2007), "An Improved Genetic Algorithm for the Traveling Salesman Problem", ICIC 2007, 208-216 | investigate: GSX |
| 21 | Tsai, Yang, Tsai and Kao (2004), "Some Issues of Designing Genetic Algorithms for Traveling Salesman Problems", *Soft Computing* 8(10), 689-697 | investigate |
| 22 | Tao and Michalewicz (1998), "Inver-Over Operator for the TSP", PPSN V, 803-812 | investigate: inver-over |
| 23 | Merz and Freisleben (1997), "Genetic Local Search for the TSP: New Results", ICEC'97, 159-164 | investigate |
| 24 | Freisleben and Merz (1996), "A Genetic Local Search Algorithm for Solving Symmetric and Asymmetric Traveling Salesman Problems", IEEE ICEC 1996, 616-621 | above (DPX) |
| 25 | Contreras-Bolton and Parada (2015), "Automatic Combination of Operators in a Genetic Algorithm to Solve the Traveling Salesman Problem", *PLoS ONE* 10(9) | investigate |
| 26 | Sengoku and Yoshihara (1998), "A Fast TSP Solver Using GA on JAVA", AROB III'98, 283-288 | investigate: GSX |
| 27 | Nguyen, Yoshihara, Yamamori and Yasunaga (2002), "Greedy Genetic Algorithms for Symmetric and Asymmetric TSPs", *IPSJ Transactions on Mathematical Modeling and Its Applications* 43(10), 165-175 | investigate; greedy crossover versions, see GX above |
| 28 | Abdoun, Abouchabaka and Tajani (2012), "Analyzing the Performance of Mutation Operators to Solve the Travelling Salesman Problem", *International Journal of Emerging Sciences* 2(1), 61-77 | title suggests mutation |
| 29 | Heymendran, Priyatharsan and Hemija (2015), "A Representation with Novel Crossover Technique of the Genetic Algorithm for the Travelling Salesmen Problem", *Research Journal of Mathematical and Statistical Sciences* 3(2), 1-3 | investigate |
| 30 | Jyotishree (2012), "Novel Knowledge Based Tabu Crossover in Genetic Algorithms", *International Journal* 2(8) | investigate: tabu crossover |
| 31 | Chawla and Bala (2014), "Solving Optimization Problem by Hybrid Genetic Algorithm Using Hill Climbing in Replacement Operator", *Journal of Recent Research Aspects* 2(4), 73-78 | investigate; title suggests replacement |
| 32 | Affenzeller and Wagner (2004), "Reconsidering the Selection Concept of Genetic Algorithms from a Population Genetics Inspired Point of View", *Cybernetics and Systems*, 701-706 | title suggests selection |
| 33 | Ismkhan and Zamanifar (2015 in the survey; *International Journal of Computer Applications* 80(6), 2013), "Study of Some Recent Crossovers Effects on Speed and Accuracy of Genetic Algorithm, Using Symmetric Travelling Salesman Problem" | cited (`recentcrossovers`); see the section above |
| 34 | Gog and Chira (2011), "Comparative Analysis of Recombination Operators in Genetic Algorithms for the Travelling Salesman Problem", HAIS 2011, 10-17 | cited (`gog2011`); check for operators not yet implemented |
| 35 | Nguyen, Yoshihara and Yasunaga (2000), "Modified Edge Recombination Operators of Genetic Algorithms for the Traveling Salesman Problem", IECON 2000, 2815-2820 | investigate: modified edge recombination |
| 36 | Kumar, Gopal and Kumar (2013); the survey lists two papers of theirs, "Novel Crossover Operator for Genetic Algorithm for Permutation Problems", *IJSCE* 3(2), 252-258, and "Alpha Cut based Novel Selection for Genetic Algorithm", *International Journal of Computer Applications*, 13-17, without saying which is 36 and which 51 | the crossover paper is implemented (`PropMC`, `propmc`); the other suggests selection |
| 37 | Abdel-Moetty and Heakil (2012), "Enhanced Traveling Salesman Problem Solving Using Genetic Algorithm Technique with Modified Sequential Constructive Crossover Operator", *IJCSNS* 12(6), 134 | investigate: modified SCX |
| 38 | Amous, Loukil, Elaoud and Dhaenens (2008), "A New Genetic Algorithm Applied to the Traveling Salesman Problem", *International Journal of Pure and Applied Mathematics* 48(2), 1-16 | investigate |
| 39 | Affenzeller and Wagner (2003); the survey lists two 2003 papers, "SASEGASA: An Evolutionary Algorithm for Retarding Premature Convergence by Self-Adaptive Selection Pressure Steering", IWANN 2003, 438-445, and "A Self-Adaptive Model for Selective Pressure Handling within the Theory of Genetic Algorithms", EUROCAST 2003, 384-393, without saying which is 39 and which 42 | titles suggest selection |
| 40 | Ray, Bandyopadhyay and Pal (2005), "New Genetic Operators for Solving TSP: Application to Microarray Gene Ordering", PReMI 2005, 617-622 | investigate: modified OX |
| 41 | Osaba, Carballedo, Díaz and Perallos (2013), "Analysis of the Suitability of Using Blind Crossover Operators in Genetic Algorithms for Solving Routing Problems", SACI 2013, 17-22 | cited (`osaba2013`); check for operators not yet implemented |
| 42 | Affenzeller and Wagner (2003), see 39 | titles suggest selection |
| 43 | Elhaddad and Gannous (2012), "Two Individual Genetic Algorithm", *World Academy of Science, Engineering and Technology* 6(3), 209-212 | investigate: modified order crossover |
| 44 | Deep and Mebrahtu (2012), "Variant of Partially Mapped Crossover for the Travelling Salesman Problems", *International Journal of Combinatorial Optimization Problems and Informatics* 3(1), 38-60 | investigate: PMX variant |
| 45 | Tao (Zhou Tao) (2008), "TSP Problem Solution Based on Improved Genetic Algorithm", ICNC 2008, vol. 1, 686-690 | implemented (`EPMX`, `zhou2008`) |
| 46 | Merz (2002), "A Comparison of Memetic Recombination Operators for the Traveling Salesman Problem", GECCO 2002, 472-479 | investigate |
| 47 | Khan (2015), "Assessing Different Crossover Operators for Travelling Salesman Problem", *IJ Intelligent Systems and Applications* 11, 19-25 | investigate |
| 48 | Chen and Smith (1996), "Commonality and Genetic Algorithms", Carnegie Mellon University, The Robotics Institute | investigate: commonality-based crossover |
| 49 | Rani and Kumar (2014), "Solving Travelling Salesman Problem Using Genetic Algorithm Based on Heuristic Crossover and Mutation Operator", *International Journal of Research in Engineering & Technology* 2(2), 27-34 | implemented (`OX6`, `rani2014`) |
| 50 | Schneider and Kirkpatrick (2006), "Application of Genetic Algorithms to TSP", *Stochastic Optimization*, 415-422 | investigate |
| 51 | Kumar, Gopal and Kumar (2013), see 36 | see 36 |
| 52 | Çolak (2010), "Genetik Algoritmalar Yardımı ile Gezgin Satıcı Probleminin Çözümü Üzerine Bir Uygulama", *Ç.Ü. Sosyal Bilimler Enstitüsü Dergisi* 19(3), 423-438 | investigate |
| 53 | Potvin (1996), "Genetic Algorithms for the Traveling Salesman Problem", *Annals of Operations Research* 63(3), 337-370 | survey; check for operators not yet implemented |
| 54 | Agarwal and Singh (2013), "Using New Variation Crossover Operator of Genetic Algorithm for Solving the Traveling Salesmen Problem", *MIT International Journal of Computer Science and Information Technology* 3(1), 35-37 | investigate |
| 55 | Nilsson (2003), "Heuristics for the Traveling Salesman Problem", Linköping University | title suggests heuristics, not GA |
| 56 | Gerşil and Alkaya (2011), "Gezgin Satıcı Problemi için Sezgisel Metotların Performans Analizi", XI. Üretim Araştırmaları Sempozyumu, 405-412 | investigate |
| 57 | Yang, Dai and Li (2010), "Adaptive Genetic Algorithm with Application for Solving Traveling Salesman Problems", ICITA 2010, 1-4 | investigate |
| 58 | Pongcharoen, Chainate and Thapatsuwan (2007), "Exploration of Genetic Parameters and Operators through Travelling Salesman Problem", *ScienceAsia* 33(2), 215-222 | investigate |
| 59 | Karaboğa (2014), *Yapay Zekâ Optimizasyon Algoritmaları*, Nobel Yayın Dağıtım | book; investigate |
| 60 | Mohebpour and Delavar (2014), "CCGDC: A New Crossover Operator for Genetic Data Clustering", *The Journal of Mathematics and Computer Science* 11, 191-208 | investigate; for clustering, may not be a permutation crossover |
| 61 | Elmas (2007 in Table 6, 2016 in the bibliography), *Yapay Zekâ Uygulamaları*, Seçkin Yayıncılık | book; investigate |
| 62 | Razali and Geraghty (2011), "Genetic Algorithm Performance with Different Selection Strategies in Solving TSP", World Congress on Engineering 2011, 2(1), 1-6 | title suggests selection |
| 63 | Louis and Li (2000), "Case Injected Genetic Algorithms for Traveling Salesman Problems", *Information Sciences* 122(2-4), 201-225 | investigate |

## From Chips-n-Salsa (Cicirello)

The permutation crossovers of Cicirello's Java library Chips-n-Salsa (package `org.cicirello.search.operators.permutations`, <https://chips-n-salsa.cicirello.org/>), described and compared in Cicirello (2023) (`cicirello2023` in `docs/source/references.bib`).
Already implemented: CX (`CX1`), enhanced edge recombination (`ERX`), NWOX (`OX6`), OX2 (`OX2`, with `u` fixed at ½), PMX (`PMX`) and UOBX (`POS`, with `u` fixed at ½).

- **PBX (position-based crossover)**, Barecke and Detyniecki, "Memetic algorithms for inexact graph matching", IEEE CEC 2007, pp. 4238-4245, doi:10.1109/CEC.2007.4425024 (`PositionBasedCrossover`).
  Not Syswerda's position-based crossover (that is `POS`): it chooses cities, each with probability ½, and a chosen city takes its position from the other parent; cities that clash try the other parent's position, and leftovers fill the empty positions from left to right, so a child inherits most positions from both parents.
  The Chips-n-Salsa example: parents `2 5 1 4 3 0` and `5 4 3 2 1 0` with cities 5 and 1 chosen give `5 2 1 4 3 0` and `4 5 3 2 1 0`.
  Read the original paper before implementing.
- **UPMX (uniform partially matched crossover)** (`UniformPartiallyMatchedCrossover`): PMX's swaps at randomly chosen positions instead of a segment; `pmx.qmd` already says Pyevolve3 does not have it.
- **PPX (precedence preservative crossover)**, two-point and uniform versions (`PrecedencePreservativeCrossover`, `UniformPrecedencePreservativeCrossover`): builds a child by taking the next unplaced city from one parent or the other; suits scheduling problems such as the steel sequencing.
- **Plain edge recombination** (`EdgeRecombination`), Whitley et al. 1989: `ERX` without the priority for common edges; would be an option of `ERX`.
- **OX as Cicirello describes it** (`OrderCrossover`): fills from the second cut point, wrapping around, where `OX` fills from the start (see the table in `ox.qmd`); would be an option of `OX`.
- **Parameter `u`** for `OX2` and `POS` (the probability that a position is chosen), as in Chips-n-Salsa's `OrderCrossoverTwo` and `UniformOrderBasedCrossover`.
