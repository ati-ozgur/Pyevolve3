"""

:mod:`GSimpleGA` -- the genetic algorithm by itself
=====================================================================

This module contains the GA Engine, the GA Engine class is responsible for all the evolutionary process.
It contains the GA Engine related funtions, like the Termination Criteria functions for convergence analysis, etc.

Default Parameters
-------------------------------------------------------------

*Number of Generations*

   Default is 100 generations

*Mutation Rate*

   Default is 0.02, which represents 2%

*Crossover Rate*

   Default is 0.9, which represents 90%

*Elitism Replacement*

   Default is 1 individual

*Population Size*

   Default is 80 individuals

*Minimax*

   >>> Consts.minimaxType["maximize"]

   Maximize the evaluation function

*DB Adapter*

   Default is **None**

*Migration Adapter*

   Default is **None**

*Interactive Mode*

   Default is **True**

*Selector (Selection Method)*

   :func:`SelectionRank.SelectorLinearRanking`

   The Linear Ranking Selection method

Class
-------------------------------------------------------------

"""


import random
import logging
import warnings
from time import time
from sys import stdout as sys_stdout
from .GPopulation import GPopulation
from .FunctionSlot import FunctionSlot
from .perturbations.MutationRate import check_gene_rate, check_mutation_count
from .representations.G1DList import G1DList
from .representations.G2DList import G2DList
from .representations.GenomeBase import GenomeBase
from .DBAdapters import DBBaseAdapter
from . import Consts
from . import Util


def RawScoreCriteria(ga_engine):
    """
        Terminate the evolution using the **bestrawscore** and **rounddecimal**
        parameter obtained from the individual

        Example:
        ```pycon
        >>> genome.setParams(bestrawscore=0.00, rounddecimal=2)
        (...)
        >>> ga_engine.terminationCriteria.set(GSimpleGA.RawScoreCriteria)
        ```
    """
    ind = ga_engine.bestIndividual()
    bestRawScore = ind.getParam("bestrawscore")
    roundDecimal = ind.getParam("rounddecimal")

    if bestRawScore is None:
        Util.raiseException("you must specify the bestrawscore parameter", ValueError)

    if ga_engine.getMinimax() == Consts.minimaxType["maximize"]:
        if roundDecimal is not None:
            return round(bestRawScore, roundDecimal) <= round(ind.score, roundDecimal)
        else:
            return bestRawScore <= ind.score
    else:
        if roundDecimal is not None:
            return round(bestRawScore, roundDecimal) >= round(ind.score, roundDecimal)
        else:
            return bestRawScore >= ind.score


def ConvergenceCriteria(ga_engine):
    """
        Terminate the evolution when the population have converged

        Example:
        ```pycon
        >>> ga_engine.terminationCriteria.set(GSimpleGA.ConvergenceCriteria)
        ```
    """
    pop = ga_engine.getPopulation()
    return pop[0] == pop[len(pop) - 1]


def RawStatsCriteria(ga_engine):
    """
        Terminate the evolution based on the raw stats

        Example:
        ```pycon
        >>> ga_engine.terminationCriteria.set(GSimpleGA.RawStatsCriteria)
        ```
    """
    stats = ga_engine.getStatistics()
    if stats["rawMax"] == stats["rawMin"]:
        if stats["rawAve"] == stats["rawMax"]:
            return True
    return False


def FitnessStatsCriteria(ga_engine):
    """
        Terminate the evoltion based on the fitness stats

        Example:
        ```pycon
        >>> ga_engine.terminationCriteria.set(GSimpleGA.FitnessStatsCriteria)
        ```
    """
    stats = ga_engine.getStatistics()
    if stats["fitMax"] == stats["fitMin"]:
        if stats["fitAve"] == stats["fitMax"]:
            return True
    return False


def NoImprovementCriteria(ga_engine):
    """
        Terminate the evolution when the best raw score has not improved for a number of generations

        The number is the GA engine parameter **noimprovement_generations** (an integer >= 1).
        The default is `Consts.CDefGANoImprovementGenerations`.
        Each generation is compared with the best score of the run so far, so it also works without elitism.
        `setGenerations` remains the upper limit.

        Example:
        ```pycon
        >>> ga_engine.setGenerations(1200)
        >>> ga_engine.setParams(noimprovement_generations=100)
        >>> ga_engine.terminationCriteria.set(GSimpleGA.NoImprovementCriteria)
        ```

        ::: {.callout-note title="Added in version 0.10"}
        The `NoImprovementCriteria` function.
        :::
    """
    patience = ga_engine.getParam("noimprovement_generations", Consts.CDefGANoImprovementGenerations)
    if isinstance(patience, bool) or not isinstance(patience, int) or patience < 1:
        Util.raiseException("noimprovement_generations must be an integer >= 1", ValueError)

    score = ga_engine.bestIndividual().score
    generation = ga_engine.getCurrentGeneration()

    if ga_engine.lastImprovement is None:
        improved = True
    elif ga_engine.getMinimax() == Consts.minimaxType["maximize"]:
        improved = score > ga_engine.lastImprovement[0]
    else:
        improved = score < ga_engine.lastImprovement[0]

    if improved:
        ga_engine.lastImprovement = (score, generation)
    return generation - ga_engine.lastImprovement[1] >= patience


class GSimpleGA(object):
    """
        GA Engine Class - The Genetic Algorithm Core

        Example:
        ```pycon
        >>> ga = GSimpleGA.GSimpleGA(genome)
        >>> ga.selector.set(Selectors.GRouletteWheel)
        >>> ga.setGenerations(120)
        >>> ga.terminationCriteria.set(GSimpleGA.ConvergenceCriteria)
        ```

        ### Parameters

        - `genome`: the `Sample Genome`
        - `interactiveMode`: this flag enables the Interactive Mode, the default is True
        - `seed`: the random seed value

        ::: {.callout-note}
        if you use the same random seed, all the runs of algorithm will be the same
        :::
    """

    selector = None
    """ This is the function slot for the selection method
    if you want to change the default selector, you must do this: ::

       ga_engine.selector.set(Selectors.GRouletteWheel) """

    stepCallback = None
    """ This is the :term:`step callback function` slot,
    if you want to set the function, you must do this: ::

       def your_func(ga_engine):
          # Here you have access to the GA Engine
          return False

       ga_engine.stepCallback.set(your_func)

    now *"your_func"* will be called every generation.
    When this function returns True, the GA Engine will stop the evolution and show
    a warning, if False, the evolution continues.
    """

    terminationCriteria = None
    """ This is the termination criteria slot, if you want to set one
    termination criteria, you must do this: ::

       ga_engine.terminationCriteria.set(GSimpleGA.ConvergenceCriteria)

    Now, when you run your GA, it will stop when the population converges.

    There are those termination criteria functions: :func:`GSimpleGA.RawScoreCriteria`,
    :func:`GSimpleGA.ConvergenceCriteria`, :func:`GSimpleGA.RawStatsCriteria`, :func:`GSimpleGA.FitnessStatsCriteria`,
    :func:`GSimpleGA.NoImprovementCriteria`

    But you can create your own termination function, this function receives
    one parameter which is the GA Engine, follows an example: ::

       def ConvergenceCriteria(ga_engine):
          pop = ga_engine.getPopulation()
          return pop[0] == pop[len(pop)-1]

    When this function returns True, the GA Engine will stop the evolution and show
    a warning, if False, the evolution continues, this function is called every
    generation.
    """

    def __init__(self, genome, seed=None, interactiveMode=True):
        """
            Initializator of GSimpleGA
        """
        if seed is not None:
            random.seed(seed)

        if not isinstance(interactiveMode, bool):
            Util.raiseException("Interactive Mode option must be True or False", TypeError)

        if not isinstance(genome, GenomeBase):
            Util.raiseException("The genome must be a GenomeBase subclass", TypeError)

        self.internalPop = GPopulation(genome)
        self.nGenerations = Consts.CDefGAGenerations
        self.pMutation = Consts.CDefGAMutationRate
        self.mutationPerGene = False  # see setMutationRate and setGeneMutationRate
        self.mutationCount = None  # see setGenomeMutationCount
        self.pCrossover = Consts.CDefGACrossoverRate
        self.nElitismReplacement = Consts.CDefGAElitismReplacement
        self.setPopulationSize(Consts.CDefGAPopulationSize)
        self.minimax = Consts.minimaxType["maximize"]
        self.elitism = True
        self.elitismReevaluation = False

        # Adapters
        self.dbAdapter = None
        self.lastDumpedGeneration = None  # generation last written to the DB adapter
        self.migrationAdapter = None

        self.time_init = None
        self.max_time = None
        self.interactiveMode = interactiveMode
        self.interactiveGen = -1

        self.selector = FunctionSlot("Selector")
        self.stepCallback = FunctionSlot("Generation Step Callback")
        self.terminationCriteria = FunctionSlot("Termination Criteria")
        self.selector.set(Consts.CDefGASelector)
        self.allSlots = (self.selector, self.stepCallback, self.terminationCriteria)

        self.internalParams = {}

        self.currentGeneration = 0
        self.lastImprovement = None  # (best raw score, its generation), kept by NoImprovementCriteria

        logging.debug("A GA Engine was created, nGenerations=%d", self.nGenerations)

    def __call__(self, *args, **kwargs):
        """
            A method to implement a callable object

            Example:
            ```pycon
            >>> ga_engine(freq_stats=10)
            ```

            ::: {.callout-note title="Added in version 0.6"}
            The callable method.
            :::
        """
        if kwargs.get("freq_stats", None):
            return self.evolve(kwargs.get("freq_stats"))
        else:
            return self.evolve()

    def setParams(self, **args):
        """
            Set the internal params

            Example:
            ```pycon
            >>> ga.setParams(gp_terminals=['x', 'y'])
            ```

            ### Parameters

            - `args`: params to save

            ..versionaddd:: 0.6
               Added the *setParams* method.
        """
        self.internalParams.update(args)

    def getParam(self, key, nvl=None):
        """
            Gets an internal parameter

            Example:
            ```pycon
            >>> ga.getParam("gp_terminals")
            ['x', 'y']
            ```

            ### Parameters

            - `key`: the key of param
            - `nvl`: if the key doesn't exist, the nvl will be returned

            ..versionaddd:: 0.6
               Added the *getParam* method.
        """
        return self.internalParams.get(key, nvl)

    def setInteractiveGeneration(self, generation):
        """
            Sets the generation in which the GA must enter in the
            Interactive Mode

            ### Parameters

            - `generation`: the generation number, use "-1" to disable

            ::: {.callout-note title="Added in version 0.6"}
            The *setInteractiveGeneration* method.
            :::
        """
        if generation < -1:
            Util.raiseException("Generation must be >= -1", ValueError)
        self.interactiveGen = generation

    def getInteractiveGeneration(self):
        """
            returns the generation in which the GA must enter in the
            Interactive Mode

            ### Returns

            the generation number or -1 if not set

            ::: {.callout-note title="Added in version 0.6"}
            The *getInteractiveGeneration* method.
            :::
        """
        return self.interactiveGen

    def setElitismReplacement(self, numreplace):
        """
            Set the number of best individuals to copy to the next generation on the elitism

            ### Parameters

            - `numreplace`: the number of individuals

            ::: {.callout-note title="Added in version 0.6"}
            The *setElitismReplacement* method.
            :::
        """
        if numreplace < 1:
            Util.raiseException("Replacement number must be >= 1", ValueError)
        self.nElitismReplacement = numreplace

    def setInteractiveMode(self, flag=True):
        """
            Enable/disable the interactive mode

            ### Parameters

            - `flag`: True or False

            .. versionadded: 0.6
               The *setInteractiveMode* method.
        """
        if not isinstance(flag, bool):
            Util.raiseException("Interactive Mode option must be True or False", TypeError)
        self.interactiveMode = flag

    def __repr__(self):
        """
            The string representation of the GA Engine
        """
        minimax_type = list(Consts.minimaxType.keys())[list(Consts.minimaxType.values()).index(self.minimax)]
        ret = "- GSimpleGA\n"
        ret += "\tPopulation Size:\t %d\n" % self.internalPop.popSize
        ret += "\tGenerations:\t\t %d\n" % self.nGenerations
        ret += "\tCurrent Generation:\t %d\n" % self.currentGeneration
        if self.mutationCount is not None:
            ret += "\tMutations per Child:\t %d\n" % self.mutationCount
        elif self.mutationPerGene:
            ret += "\tGene Mutation Rate:\t %g\n" % self.pMutation
        else:
            ret += "\tMutation Rate:\t\t %.2f\n" % self.pMutation
        ret += "\tCrossover Rate:\t\t %.2f\n" % self.pCrossover
        ret += "\tMinimax Type:\t\t %s\n" % minimax_type.capitalize()
        ret += "\tElitism:\t\t %s\n" % self.elitism
        ret += "\tElitism Replacement:\t %d\n" % self.nElitismReplacement
        ret += "\tElitism Reevaluation:\t %s\n" % self.elitismReevaluation
        ret += "\tDB Adapter:\t\t %s\n" % self.dbAdapter
        for slot in self.allSlots:
            ret += "\t" + slot.__repr__()
        ret += "\n"
        return ret

    def setMigrationAdapter(self, migration_adapter=None):
        """
            Sets the Migration Adapter

            ::: {.callout-note title="Added in version 0.6"}
            The `setMigrationAdapter` method.
            :::
        """

        self.migrationAdapter = migration_adapter
        if self.migrationAdapter is not None:
            self.migrationAdapter.setGAEngine(self)

    def setDBAdapter(self, dbadapter=None):
        """
            Sets the DB Adapter of the GA Engine

            ### Parameters

            - `dbadapter`: one of the `DBAdapters` classes instance

            ::: {.callout-warning}
            the use the of a DB Adapter can reduce the speed performance of the
            Genetic Algorithm.
            :::
        """
        if (dbadapter is not None) and (not isinstance(dbadapter, DBBaseAdapter)):
            Util.raiseException("The DB Adapter must be a DBBaseAdapter subclass", TypeError)
        self.dbAdapter = dbadapter

    def setPopulationSize(self, size):
        """
            Sets the population size, calls setPopulationSize() of GPopulation

            ### Parameters

            - `size`: the population size

            ::: {.callout-note}
            the population size must be >= 2
            :::
        """
        if size < 2:
            Util.raiseException("population size must be >= 2", ValueError)
        self.internalPop.setPopulationSize(size)

    def setSortType(self, sort_type):
        """
            Sets the sort type, Consts.sortType["raw"]/Consts.sortType["scaled"]

            Example:
            ```pycon
            >>> ga_engine.setSortType(Consts.sortType["scaled"])
            ```

            ### Parameters

            - `sort_type`: the Sort Type
        """
        if sort_type not in list(Consts.sortType.values()):
            Util.raiseException("sort type must be a Consts.sortType type", TypeError)
        self.internalPop.sortType = sort_type

    def setMutationRate(self, rate):
        """
            Sets the mutation rate, between 0.0 and 1.0

            For most mutators this rate has two meanings:

            - while the rate times the number of genes is below 1, every gene is mutated with this probability, so some children do not change
            - from 1 on, every child gets that number of mutations, rounded, at random places

            With 50 genes, the rate 0.01 is a chance of 1% for every gene, and the rate 0.02 is one mutation in every child.
            `setGeneMutationRate` and `setGenomeMutationCount` have one meaning each.
            The permutation mutators make one move per child with this probability.

            ### Parameters

            - `rate`: the rate, between 0.0 and 1.0
        """  # noqa: E501
        if (rate > 1.0) or (rate < 0.0):
            Util.raiseException("Mutation rate must be >= 0.0 and <= 1.0", ValueError)
        self.pMutation = rate
        self.mutationPerGene = False
        self.mutationCount = None

    def setGeneMutationRate(self, rate):
        """
            Sets the probability that a gene is mutated, between 0.0 and 1.0

            Every gene gets its own chance, as in most books, so the number of mutations differs from child to child.
            It replaces `setMutationRate` and `setGenomeMutationCount`: the last call counts.

            The step raises a `ValueError` for a mutator that makes at most one move per child, e.g. the permutation mutators: they have no rate per gene.

            ::: {.callout-note title="Added in version 0.10"}
            The `setGeneMutationRate` method.
            :::

            ### Parameters

            - `rate`: the rate, between 0.0 and 1.0
        """  # noqa: E501
        self.setMutationRate(rate)
        self.mutationPerGene = True

    def setGenomeMutationCount(self, count):
        """
            Sets the number of mutations that every child gets, at random places

            A place can be drawn twice, and a new value can be equal to the old one, so a child can have fewer changed genes.
            A swap is one mutation, but it moves two genes.
            It replaces `setMutationRate` and `setGeneMutationRate`: the last call counts.

            The step raises a `ValueError` for a mutator that cannot make a given number of mutations, e.g. the permutation mutators and the block mutators.

            ::: {.callout-note title="Added in version 0.10"}
            The `setGenomeMutationCount` method.
            :::

            ### Parameters

            - `count`: the number of mutations, a whole number of at least 0
        """  # noqa: E501
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            Util.raiseException("The number of mutations must be a whole number >= 0", ValueError)
        self.mutationCount = count

    def _mutationArguments(self):
        """
            Returns the arguments for the mutators, after a check that the mutators fit to the setting
        """
        if self.mutationCount is not None:
            check_mutation_count(self.internalPop[0])
            # a mutator does nothing if pmut is 0, and reads the number from mutation_count otherwise
            return {"pmut": float(self.mutationCount > 0), "mutation_count": self.mutationCount, "ga_engine": self}
        arguments = {"pmut": self.pMutation, "ga_engine": self}
        if self.mutationPerGene:
            check_gene_rate(self.internalPop[0])
            arguments["per_gene"] = True
        return arguments

    def setCrossoverRate(self, rate):
        """
            Sets the crossover rate, between 0.0 and 1.0

            ### Parameters

            - `rate`: the rate, between 0.0 and 1.0
        """
        if (rate > 1.0) or (rate < 0.0):
            Util.raiseException("Crossover rate must be >= 0.0 and <= 1.0", ValueError)
        self.pCrossover = rate

    def setGenerations(self, num_gens):
        """
            Sets the number of generations to evolve

            ### Parameters

            - `num_gens`: the number of generations
        """
        if num_gens < 1:
            Util.raiseException("Number of generations must be >= 1", ValueError)
        self.nGenerations = num_gens

    def getGenerations(self):
        """
            Return the number of generations to evolve

            ### Returns

            the number of generations

            ::: {.callout-note title="Added in version 0.6"}
            Added the *getGenerations* method
            :::
        """
        return self.nGenerations

    def getMinimax(self):
        """
            Gets the minimize/maximize mode

            ### Returns

            the Consts.minimaxType type
        """
        return self.minimax

    def setMinimax(self, mtype):
        """
            Sets the minimize/maximize mode, use Consts.minimaxType

            ### Parameters

            - `mtype`: the minimax mode, from Consts.minimaxType
        """
        if mtype not in list(Consts.minimaxType.values()):
            Util.raiseException("Minimax must be maximize or minimize", TypeError)
        self.minimax = mtype

    def getCurrentGeneration(self):
        """
            Gets the current generation

            ### Returns

            the current generation
        """
        return self.currentGeneration

    def setElitism(self, flag):
        """
            Sets the elitism option, True or False

            ### Parameters

            - `flag`: True or False
        """
        if not isinstance(flag, bool):
            Util.raiseException("Elitism option must be True or False", TypeError)
        self.elitism = flag

    def setElitismReevaluation(self, flag):
        """
            Sets whether the elitism evaluates the best individuals of the old population again, True or False (the default)

            With `True`, the elitism calls `evaluate()` on each of the `nElitismReplacement` best individuals of the old population, before it compares them with the best children.
            Use it only for an evaluator that can give another score to the same genome, e.g. a random simulation or a problem that changes during the run: an individual that was lucky once then does not stay the best one forever.
            With a deterministic evaluator the scores stay the same, so `True` gives the same run with more evaluations (e.g. 6 more per generation with 6 elites).

            ### Parameters

            - `flag`: True or False

            ::: {.callout-note title="Added in version 0.9"}
            The *setElitismReevaluation* method.
            :::

            ::: {.callout-note title="Changed in version 0.10"}
            The default is now `False`.
            :::
        """  # noqa: E501
        if not isinstance(flag, bool):
            Util.raiseException("Elitism reevaluation option must be True or False", TypeError)
        self.elitismReevaluation = flag

    def getDBAdapter(self):
        """
            Gets the DB Adapter of the GA Engine

            ### Returns

            a instance from one of the `DBAdapters` classes
        """
        return self.dbAdapter

    def setMaxTime(self, seconds):
        """
            Sets the maximun evolve time of the GA Engine

            ### Parameters

            - `seconds`: maximum time in seconds
        """
        self.max_time = seconds

    def getMaxTime(self):
        """
            Get the maximun evolve time of the GA Engine

            ### Returns

            True or False
        """
        return self.max_time

    def bestIndividual(self):
        """
            Returns the population best individual

            ### Returns

            the best individual
        """
        return self.internalPop.bestRaw()

    def worstIndividual(self):
        """
            Returns the population worst individual

            ### Returns

            the best individual
        """
        return self.internalPop.worstRaw()

    def initialize(self):
        """
            Initializes the GA Engine. Create and initialize population
        """
        self.internalPop.create(minimax=self.minimax)
        self.internalPop.initialize(ga_engine=self)
        self._warn_about_default_mutator()
        logging.debug("The GA Engine was initialized !")

    def _warn_about_default_mutator(self):
        """ The default mutator of a list only swaps genes: right for a permutation, a trap for everything else"""
        genome = self.internalPop.oneSelfGenome
        mutations = self.pMutation if self.mutationCount is None else self.mutationCount
        if not (isinstance(genome, (G1DList, G2DList)) and genome.mutator.is_default and mutations > 0):
            return
        flat = isinstance(genome, G1DList)
        name = "G1DList" if flat else "G2DList"
        genes = [sorted(individual.genomeList if flat else sum(individual.genomeList, []), key=repr)
                 for individual in self.internalPop]
        if any(other != genes[0] for other in genes):  # in a permutation, every individual has the same genes
            warnings.warn(
                f"This {name} uses its default mutator, {name}MutatorSwap, which only exchanges genes and never makes "
                "a new value, so the evolution can stop improving early. Choose a mutator that changes values, e.g. "
                f"genome.mutator.set({name}MutatorIntegerRange), or set {name}MutatorSwap yourself if you want it.",
                stacklevel=4)

    def getPopulation(self):
        """
            Return the internal population of GA Engine

            ### Returns

            the population (`GPopulation.GPopulation`)
        """
        return self.internalPop

    def getStatistics(self):
        """
            Gets the Statistics class instance of current generation

            ### Returns

            the statistics instance (`Statistics.Statistics`)
        """
        return self.internalPop.getStatistics()

    def step(self):  # noqa: C901, PLR0912, PLR0915
        """
            Just do one step in evolution, one generation
        """
        newPop = GPopulation(self.internalPop)
        logging.debug("Population was cloned.")

        size_iterate = len(self.internalPop)

        # Odd population size
        if size_iterate % 2 != 0:
            size_iterate -= 1

        mutation_arguments = self._mutationArguments()
        crossover_empty = self.select(popID=self.currentGeneration).crossover.isEmpty()

        for i in range(0, size_iterate, 2):
            genomeMom = self.select(popID=self.currentGeneration)
            genomeDad = self.select(popID=self.currentGeneration)

            if not crossover_empty and self.pCrossover >= 1.0:
                for it in genomeMom.crossover.applyFunctions(mom=genomeMom, dad=genomeDad, count=2):
                    (sister, brother) = it
            else:
                if not crossover_empty and Util.randomFlipCoin(self.pCrossover):
                    for it in genomeMom.crossover.applyFunctions(mom=genomeMom, dad=genomeDad, count=2):
                        (sister, brother) = it
                else:
                    sister = genomeMom.clone()
                    brother = genomeDad.clone()

            sister.mutate(**mutation_arguments)
            brother.mutate(**mutation_arguments)

            newPop.internalPop.append(sister)
            newPop.internalPop.append(brother)

        # The last child of an odd-sized population: one child, created and mutated like the others
        if len(self.internalPop) % 2 != 0:
            genomeMom = self.select(popID=self.currentGeneration)
            genomeDad = self.select(popID=self.currentGeneration)

            if not crossover_empty and Util.randomFlipCoin(self.pCrossover):
                for it in genomeMom.crossover.applyFunctions(mom=genomeMom, dad=genomeDad, count=1):
                    (sister, brother) = it
            else:
                sister = random.choice([genomeMom, genomeDad])
                sister = sister.clone()

            sister.mutate(**mutation_arguments)

            newPop.internalPop.append(sister)

        logging.debug("Evaluating the new created population.")
        newPop.evaluate()

        # bestRaw() sorts a population only with the scaled sort type:
        # sort here so that, with the raw sort type too, the elitism compares the old best with the best children
        # and replaces the worst ones.
        newPop.sort()

        if self.elitism:
            logging.debug("Doing elitism.")
            if self.getMinimax() == Consts.minimaxType["maximize"]:
                for i in range(self.nElitismReplacement):
                    # re-evaluate before being sure this is the best
                    if self.elitismReevaluation:
                        self.internalPop.bestRaw(i).evaluate()
                    if self.internalPop.bestRaw(i).score > newPop.bestRaw(i).score:
                        newPop[len(newPop) - 1 - i] = self.internalPop.bestRaw(i)
            elif self.getMinimax() == Consts.minimaxType["minimize"]:
                for i in range(self.nElitismReplacement):
                    # re-evaluate before being sure this is the best
                    if self.elitismReevaluation:
                        self.internalPop.bestRaw(i).evaluate()
                    if self.internalPop.bestRaw(i).score < newPop.bestRaw(i).score:
                        newPop[len(newPop) - 1 - i] = self.internalPop.bestRaw(i)

        self.internalPop = newPop
        self.internalPop.sort()

        logging.debug("The generation %d was finished.", self.currentGeneration)

        self.currentGeneration += 1

        if self.max_time:
            total_time = time() - self.time_init
            if total_time > self.max_time:
                return True
        return self.currentGeneration == self.nGenerations

    def printStats(self):
        """
            Print generation statistics

            ### Returns

            the printed statistics as string

            ::: {.callout-note title="Changed in version 0.6"}
            The return of *printStats* method.
            :::
        """
        percent = self.currentGeneration * 100 / float(self.nGenerations)
        message = "Gen. %d (%.2f%%):" % (self.currentGeneration, percent)
        logging.info(message)
        print(message, end=" ")
        sys_stdout.flush()
        self.internalPop.statistics()
        stat_ret = self.internalPop.printStats()
        return message + stat_ret

    def printTimeElapsed(self):
        """
            Shows the time elapsed since the begin of evolution
        """
        total_time = time() - self.time_init
        print("Total time elapsed: %.3f seconds." % total_time)
        return total_time

    def dumpStatsDB(self):
        """
            Dumps the current statistics to database adapter
        """
        logging.debug("Dumping stats to the DB Adapter")
        self.internalPop.statistics()
        self.dbAdapter.insert(self)
        self.lastDumpedGeneration = self.currentGeneration

    def evolve(self, freq_stats=0):  # noqa: C901, PLR0912, PLR0915
        """
            Do all the generations until the termination criteria, accepts
            the freq_stats (default is 0) to dump statistics at n-generation

            Example:
            ```pycon
            >>> ga_engine.evolve(freq_stats=10)
            (...)
            ```

            ### Parameters

            - `freq_stats`: if greater than 0, the statistics will be
                                 printed every freq_stats generation.

            ### Returns

            returns the best individual of the evolution

            ::: {.callout-note title="Added in version 0.6"}
            the return of the best individual
            :::
        """

        stopFlagCallback = False
        stopFlagTerminationCriteria = False

        self.time_init = time()
        self.lastDumpedGeneration = None
        self.lastImprovement = None

        logging.debug("Starting the DB Adapter and the Migration Adapter if any")
        if self.dbAdapter:
            self.dbAdapter.open(self)
        if self.migrationAdapter:
            self.migrationAdapter.start()

        self.initialize()
        self.internalPop.evaluate()
        self.internalPop.sort()
        logging.debug("Starting loop over evolutionary algorithm.")

        try:
            while True:

                if not self.stepCallback.isEmpty():
                    for it in self.stepCallback.applyFunctions(self):
                        stopFlagCallback = it

                if not self.terminationCriteria.isEmpty():
                    for it in self.terminationCriteria.applyFunctions(self):
                        stopFlagTerminationCriteria = it

                if freq_stats:
                    if (self.currentGeneration % freq_stats == 0) or (self.getCurrentGeneration() == 0):
                        self.printStats()

                if self.dbAdapter:
                    if self.currentGeneration % self.dbAdapter.getStatsGenFreq() == 0:
                        self.dumpStatsDB()

                if stopFlagTerminationCriteria:
                    logging.debug("Evolution stopped by the Termination Criteria !")
                    if freq_stats:
                        print("\n\tEvolution stopped by Termination Criteria function !\n")
                    break

                if stopFlagCallback:
                    logging.debug("Evolution stopped by Step Callback function !")
                    if freq_stats:
                        print("\n\tEvolution stopped by Step Callback function !\n")
                    break

                if self.step():
                    break

        except KeyboardInterrupt:
            logging.debug("CTRL-C detected, finishing evolution.")
            if freq_stats:
                print("\n\tA break was detected, you have interrupted the evolution !\n")

        if freq_stats != 0:
            self.printStats()
            self.printTimeElapsed()

        if self.dbAdapter:
            logging.debug("Closing the DB Adapter")
            # The loop dumps before each step, so the generation the last step produced is not written yet
            if self.lastDumpedGeneration != self.currentGeneration:
                self.dumpStatsDB()
            self.dbAdapter.commitAndClose()

        if self.migrationAdapter:
            logging.debug("Closing the Migration Adapter")
            self.migrationAdapter.stop()

        return self.bestIndividual()

    def select(self, **args):
        """
            Select one individual from population

            ### Parameters

            - `args`: this parameters will be sent to the selector
        """
        for it in self.selector.applyFunctions(self.internalPop, **args):
            return it
