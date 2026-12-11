# New crossovers to-do

Permutation crossovers from the literature that Pyevolve3 does not implement yet.
For each one, follow the usual process: get the original paper (ask for the PDF if it cannot be downloaded), implement it as the paper describes, add it to `CROSSOVERS` in `pyevolve/planning/tsp_helper.py` (and to `DISTANCE_AWARE_CROSSOVERS` if it needs distances), to the golden file, to `PERMUTATION_CROSSOVERS` in `tests/test_permutation_invariants.py`, add a page `docs/source/crossovers/<name>.qmd` and literature tests for the paper's worked examples.

## EAX (edge assembly crossover): what is left

EAX-Single with the greedy selection is implemented (`EAX`, `pyevolve/perturbations/permutation/assembly.py`, December 2026), ported from the authors' C++ code GA-EAX (<https://github.com/nagata-yuichi/GA-EAX>, MIT licence), the code of Nagata and Kobayashi (2013, `nagata2013`); `tests/test_crossovers_eax.py` replays the C++ code's random draws (`tools/eax_cpp_reference/generate.py`).
The papers themselves (Nagata and Kobayashi 1997, ICGA, pp. 450-457, `nagata1997`; 2013, *INFORMS Journal on Computing* 25(2), 346-363, doi [10.1287/ijoc.1120.0506](https://doi.org/10.1287/ijoc.1120.0506)) were not read; ask for the PDFs before any of the following.

- **EAX-Rand**, the E-sets of the 1997 paper (AB-cycles chosen at random); not in the C++ code, so it needs the 1997 paper.
- **Block2**, the localized E-sets of stage II of the 2013 GA (`fFlagC[1] = 2`: `SetWeight`, `Search_Eset`, a tabu search over the AB-cycles near a centre AB-cycle); about 300 lines of `cross.cpp`, portable the same way as EAX-Single, as an option `eax_eset`.
- **Entropy-preserving selection** (`fFlagC[0] = 4`, the C++ default): needs the edge frequencies of the whole population, which a crossover does not see; it would be a GA (replacement) feature, not a crossover option.
- **EAX for the asymmetric TSP**, Nagata and Soler, "A new genetic algorithm for the asymmetric traveling salesman problem", *Expert Systems with Applications* 39(10), 8947-8953, 2012, doi [10.1016/j.eswa.2012.02.029](https://doi.org/10.1016/j.eswa.2012.02.029) (`nagata2012`, accepted manuscript [PDF](https://riunet.upv.es/bitstream/10251/36442/7/Nagata_definitiva.pdf), read in December 2026).
  The steps of EAX (section 2.1), but with arcs whose direction never changes.
  - **AB-cycles:** the graph is the arcs of A and B minus the arcs they share (step 1); an AB-cycle goes forward along an arc of A and backward along an arc of B (step 2).
    Every city has one outgoing arc of A and one incoming arc of B, so the walk has no choice and the AB-cycles are "uniquely determined", unlike the random walks of the symmetric code.
  - **Joining subtours (step 5):** the smallest subtour first, to the other subtour that adds the least cost, by removing one arc of each and adding the two arcs that keep every arc pointing the same way: one way only, no reversal.
    The paper does not say which pairs of arcs are searched (no nearest-city lists like the 10 / 50 of GA-EAX), and GA-EAX has no ATSP code; that choice would be ours (e.g. the same 10 / 50 nearest cities).
  - **E-sets:** EAX-1AB (our EAX-Single) and EAX-Rand (each AB-cycle with probability 0.5) are compared; Block2 is not used ("no significant improvement").
  - **Selection:** the shortest child, by tour cost; the entropy evaluation of the symmetric GA did not help on ATSP instances.
    This is the greedy selection `EAX` already uses.
  - **GA (not a crossover feature):** initial tours by a 3-opt hill climber that keeps the arcs' direction (removes (v1,v2), (v3,v4), (v5,v6), adds (v1,v4), (v3,v6), (v5,v2), v4 among the 10 nearest of v1, don't-look bits, section 2.3); replacement "SEL2" (Algorithm 1): a child shorter than A replaces A if it has fewer different arcs to A than to B, else B if it is also shorter than B (the symmetric GA, "SEL1", only replaces A), which keeps the population more diverse.
    Npop 100 or 300, at most 30 children per pair, stop after 20 generations without improvement.
  - **Results:** SEL2 + EAX-1AB was the best setup (SEL2 + EAX-Rand as good but slower); with Npop = 300 it found the optimum in all 100 runs of 26 of the 27 TSPLIB ATSP instances (94 on ftv44), and the optimum of 121 of the 126 instances of Soler et al. (2008).
  - **Why for Pyevolve3:** `EAX` treats edges as undirected, so on asymmetric distances (the steel transition costs) it may reverse paths whose cost depends on the direction; an `EAX` option (e.g. `eax_asymmetric`) or a separate `AEAX` would be simpler than the symmetric code (no random walk, one way to join).
    SEL2 could be a `GSimpleGA` replacement option, useful with the symmetric EAX too.
- A 2025 study of how much EAX depends on its AB-cycles and repair, [arXiv:2505.00803](https://arxiv.org/abs/2505.00803), may be worth reading for the docs page.

## GPX2 (partition crossover): what is left

GPX2 is implemented (`GPX2`, `pyevolve/perturbations/permutation/partition.py`, December 2026), written from Tinós, Whitley and Ochoa (2020), *Evolutionary Computation* 28(2), 255-288 (`tinos2020`); the authors' code (<https://github.com/rtinos/gpx2>) is GPL, so it is only run as a black box (`tools/gpx2_cpp_reference/generate.py`).
The page `docs/source/crossovers/gpx2.qmd` lists where it differs from the paper (fusion of any neighbouring pair, nested fusion found as runs of mom's sequence of candidates instead of high-level cuts).

- **The paper's high-level cuts** (Procedure 6) as the paper describes them, to compare with the runs used now.
- **GPX**, the original partition crossover (Whitley, Hains and Howe 2009, 2010: `whitley2009`, `whitley2010`): only components with two portals, no ghost cities; a smaller, faster operator, and a baseline for GPX2.
- **GAPX**, the generalized asymmetric partition crossover for the ATSP (Tinós, Whitley and Ochoa, GECCO 2014, pp. 501-508; fusion type 1 added in Tinós and Whitley, CEC 2018): works on the directed graph, with ghost cities and components of more than two portals; needs the papers.
  GPX2 treats edges as undirected, so on asymmetric costs (the steel transition costs) it compares paths in either direction.
- **A memetic GA** (2-opt or Or-opt on every child, see `todo.md`): GPX2 needs parents that are local optima.

## From Ismkhan and Zamanifar (2013)

Ismkhan and Zamanifar, "Study of Some Recent Crossovers Effects on Speed and Accuracy of Genetic Algorithm, Using Symmetric Travelling Salesman Problem", *International Journal of Computer Applications* 80(6), 1-6, 2013 ([arXiv:1504.02590](https://arxiv.org/abs/1504.02590), `recentcrossovers` in `docs/source/references.bib`) compares nine crossovers in a GA with 2-opt and 3-opt local search on six TSPLIB instances (eil51, eil76, kroA100, kroA200, a280 and lin318; the text also names eil101, which Table 1 does not report).
PMX, EPMX, the versions of GX (`GX` with `gx_version`: GX [2] `"nearest"`, GX [3][4] `"neighbours"`, GX [5] `"sample"`, VGX `"very_greedy"`, from the paper's descriptions, as the originals are not freely available), DPX (`DPX`, Freisleben and Merz 1996), GSX-0, GSX-1 and GSX-2 (`GSX` with `gsx_version`, Nguyen et al. 2002; Ismkhan and Zamanifar's reference [9] for GSX-2 is in fact Freisleben and Merz) and UHX (`UHX`, the heuristic crossover of Vahdati, Yaghoubi, Poostchi and Naghibi 2009, from their paper; its heuristic mutation is in `todo-new-mutations.md`) are implemented (December 2026); these are not.

### Still to do

- **DPX for the asymmetric TSP**, Freisleben and Merz (ICEC 1996, `freisleben1996icec`): `DPX` is the symmetric version; the asymmetric one keeps the directed edges both parents share and reconnects respecting direction, but the paper does not describe its greedy reconnection in detail.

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
- **GSX**, [20] Li and Zhang 2007 and [26] Sengoku and Yoshihara 1998: implemented (`GSX`, with GSX-0, GSX-1 and GSX-2).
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
| 11 | Ghoseiri and Sarhadi (2007), "A 2opt-DPX Genetic Local Search for Solving Symmetric Traveling Salesman Problem", IEEM 2007, 903-906 | investigate; DPX is implemented (`DPX`) |
| 12 | Mathias and Whitley (1992), "Genetic Operators, the Fitness Landscape and the Traveling Salesman Problem", PPSN II, 219-228 | investigate |
| 13 | Mitchell, O'Donoghue and Trenaman (2000), "A New Operator for Efficient Evolutionary Solutions to the Travelling Salesman Problem", Applied Informatics, 771-774 | investigate: crossover & clean up |
| 14 | Martinovic and Bajer (2011), "Impact of Double Operators on the Performance of a Genetic Algorithm for Solving the Traveling Salesman Problem", SEMCCO 2011, 290-298 | investigate |
| 15 | Freisleben and Merz (1996), "New Genetic Local Search Operators for the Traveling Salesman Problem", PPSN IV, 890-899 | implemented (`DPX`, `freisleben1996ppsn`) |
| 16 | Katayama, Hirabayashi and Narihisa (1999), "Performance Analysis for Crossover Operators of Genetic Algorithm", *Systems and Computers in Japan* 30(2), 20-30 | investigate |
| 17 | Starkweather, McDaniel, Mathias, Whitley and Whitley (1991), "A Comparison of Genetic Sequencing Operators", ICGA, 69-76 | cited (`starkweather1991`); OX, OX2, POS, CX, ERX implemented |
| 18 | Maekawa, Mori, Tamaki, Kita and Nishikawa (1997), "A Genetic Solution for the Traveling Salesman Problem by means of a Thermodynamical Selection Rule", *Transactions of the Society of Instrument and Control Engineers* 33(9), 939-946 | investigate; title suggests selection |
| 19 | Tang and Leung (1994), "A Modified Edge Recombination Operator for the Travelling Salesman Problem", PPSN III, 180-188 | investigate: modified edge recombination |
| 20 | Li and Zhang (2007), "An Improved Genetic Algorithm for the Traveling Salesman Problem", ICIC 2007, 208-216 | GSX implemented (`GSX`) |
| 21 | Tsai, Yang, Tsai and Kao (2004), "Some Issues of Designing Genetic Algorithms for Traveling Salesman Problems", *Soft Computing* 8(10), 689-697 | investigate |
| 22 | Tao and Michalewicz (1998), "Inver-Over Operator for the TSP", PPSN V, 803-812 | investigate: inver-over |
| 23 | Merz and Freisleben (1997), "Genetic Local Search for the TSP: New Results", ICEC'97, 159-164 | investigate; free copy at <https://www.cse.unr.edu/~sushil/class/gas/papers/GeneticLocalSearchForTSP.pdf> |
| 24 | Freisleben and Merz (1996), "A Genetic Local Search Algorithm for Solving Symmetric and Asymmetric Traveling Salesman Problems", IEEE ICEC 1996, 616-621 | implemented (`DPX`, `freisleben1996icec`) |
| 25 | Contreras-Bolton and Parada (2015), "Automatic Combination of Operators in a Genetic Algorithm to Solve the Traveling Salesman Problem", *PLoS ONE* 10(9) | investigate |
| 26 | Sengoku and Yoshihara (1998), "A Fast TSP Solver Using GA on JAVA", AROB III'98, 283-288 | GSX implemented (`GSX`) |
| 27 | Nguyen, Yoshihara, Yamamori and Yasunaga (2002), "Greedy Genetic Algorithms for Symmetric and Asymmetric TSPs", *IPSJ Transactions on Mathematical Modeling and Its Applications* 43(10), 165-175 | GSX-2 implemented (`GSX`, `nguyen2002`); its GX versions: see GX above |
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
Already implemented: OX (`OX` with `ox_read_from_start`), CX (`CX1`), edge recombination (`ERX` with `erx_plain`), enhanced edge recombination (`ERX`), NWOX (`OX6`), OX2 (`OX2`, `u` as `ox2_u`), PMX (`PMX`), UPMX (`UPMX`), PPX (`PPX`), UPPX (`UPPX`), PBX (`PBX`) and UOBX (`POS`, `u` as `pos_u`).

Nothing from this library is left; PPX and UPPX were checked against Bierwirth, Mattfeld and Kopfer (1996) in December 2026.

## Not planned

Crossovers that need data of a particular problem beyond a tour (and distances), that are not permutation crossovers, or whose papers leave too much open to implement them faithfully; the priority is permutation crossovers for the TSP and related routing problems, so these are only recorded so that they are not looked at again.

- **ATCS-based crossover**, Kırlık, Kartal and Hasgül, "A New Crossover Operator for Single Machine Total Weighted Tardiness Problem with Sequence Dependent Setup Times", *Gazi University Journal of Science* 25(1), 127-136, 2012 (<https://dergipark.org.tr/en/pub/gujs/article/97344>, open access).
  PMX's segment and holes, with the holes filled from left to right by the job of highest priority under the ATCS rule of Lee et al. (1997), which needs processing times, weights, due dates, a setup-time matrix and the instance parameters k1 and k2; compared only with PMX, on Cicirello's 120 instances of 60 jobs.
  Pyevolve3 has no single machine tardiness problem; the equations are garbled in the PDF's text, β is not given, and figure 2's O2 holds job 13 twice and lacks job 6.
  The reusable idea, PMX with the holes filled greedily by a priority function (for the TSP: the nearest city to the previous one), could be a small option of PMX; the steel slab sequencing (`pyevolve.planning.steel`) has sequence-dependent costs but no due dates or weights.
- **Differential evolution rules as the crossover of MOEA/D**, Altınöz, "Best Member Detection and Using as Differential Evolution Crossover Operator in Decomposition-based Multiobjective Optimization Algorithm", *Computer Science* (IDAP-2022), 52-67, 2022, doi [10.53070/bbd.1173588](https://doi.org/10.53070/bbd.1173588) (<https://dergipark.org.tr/en/pub/bbd/article/1173588>).
  Not a permutation crossover: in the multiobjective MOEA/D on real-valued vectors, SBX is replaced by DE/best/1, DE/best/2, DE/current-to-best/1 and DE/current-to-best/2 (e.g. `x_best + F (x_r1 - x_r2)`), with three ways of choosing the "best" member when there are several objectives.
  Pyevolve3 has no multiobjective algorithm, MOEA/D or differential evolution (only SBX, `G1DListCrossoverRealSBX`, for real-valued `G1DList`), and its crossover slot gets two parents, not the several individuals and best member the DE rules need.
- **Pointer based crossover (PBX) and its ants**, Ismkhan and Zamanifar, "Using Ants as a Genetic Crossover Operator in GLS to Solve STSP", SoCPaR 2010, pp. 344-348 (`ismkhan2010` in `docs/source/references.bib`; the PDF is with the user).
  From a random city c, "three (or more)" pointers on each parent; the child takes the nearest pointed city, only its pointer moves on, and a pointer that reaches another's starting position is removed, so the pointers walk the segments between them.
  The paper leaves open where the pointers go: the text puts one on c's right neighbour in each parent, but figure 5 puts them at positions 1, 2 and 4 of both parents, so none of the mother's is on 4's right neighbour; nor does it say what a pointer does at the end of the list or on a city already in the child, or how ties are broken.
  Its example shows two steps only, and the second picks 1 but prints the child as `4 5 2`.
  The "ant" of the title chooses among the pointed cities with the ant colony system rule, so it needs a pheromone matrix updated at every step and by the best tour of every generation, state that a crossover function does not keep.
  Its name clashes with `PBX` (Barecke and Detyniecki), and it is weak: in the authors' IGX paper (Ismkhan and Zamanifar 2012, their reference [12] "PBX"), its average tours were 2.3 % to 13.8 % above the optimum, behind UHX, VGX, DPX and IGX on all six instances, and its GA was slower than IGX's.
  If wanted, it could be an option of `UHX` with written choices for the open points (e.g. pointers on c's neighbours and at random positions).
