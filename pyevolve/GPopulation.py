"""
    ## `GPopulation` -- the population module

    This module contains the `GPopulation.GPopulation` class, which is reponsible
    to keep the population and the statistics.

    ### Default Parameters

    *Sort Type*

    ```pycon
    >>> Consts.sortType["scaled"]
    ```

       The scaled sort type

    *Minimax*

    ```pycon
    >>> Consts.minimaxType["maximize"]
    ```

       Maximize the evaluation function

    *Scale Method*

       `Scaling.LinearScaling`

       The Linear Scaling scheme

    ### Class
"""


from . import Consts
from .FunctionSlot import FunctionSlot
from .Statistics import Statistics
from math import sqrt as math_sqrt
import logging

try:
    from multiprocessing import cpu_count, Pool
    CPU_COUNT = cpu_count()
    MULTI_PROCESSING = True if CPU_COUNT > 1 else False
    logging.debug("You have %d CPU cores, so the multiprocessing state is %s", CPU_COUNT, MULTI_PROCESSING)
except ImportError:
    MULTI_PROCESSING = False
    logging.debug("You don't have multiprocessing support for your Python version !")


def key_raw_score(individual):
    """
        A key function to return raw score

        ### Parameters

        - `individual`: the individual instance

        ### Returns

        the individual raw score

        ::: {.callout-note}
        this function is used by sort() and the max()/min() python functions
        :::
    """
    return individual.score


def key_fitness_score(individual):
    """
        A key function to return fitness score, used by sort() and max()/min()

        ### Parameters

        - `individual`: the individual instance

        ### Returns

        the individual fitness score

        ::: {.callout-note}
        this function is used by the max()/min() python functions
        :::
    """
    return individual.fitness


def multiprocessing_eval(ind):
    """
        Internal used by the multiprocessing
    """
    ind.evaluate()
    return ind.score


def multiprocessing_eval_full(ind):
    """ Internal used by the multiprocessing (full copy)"""
    ind.evaluate()
    return ind


class GPopulation(object):
    """
        GPopulation Class - The container for the population

        **Examples**
           Get the population from the `GSimpleGA.GSimpleGA` (GA Engine) instance
        ```pycon
        >>> pop = ga_engine.getPopulation()
        ```

           Get the best fitness individual
        ```pycon
        >>> bestIndividual = pop.bestFitness()
        ```

           Get the best raw individual
        ```pycon
        >>> bestIndividual = pop.bestRaw()
        ```

           Get the statistics from the `Statistics.Statistics` instance
        ```pycon
        >>> stats = pop.getStatistics()
        >>> print stats["rawMax"]
        10.4
        ```

           Iterate, get/set individuals
        ```pycon
        >>> for ind in pop:
        >>>   print ind
        (...)
        ```

        ```pycon
        >>> for i in range(len(pop)):
        >>>    print pop[i]
        (...)
        ```

        ```pycon
        >>> pop[10] = newGenome
        >>> pop[10].fitness
        12.5
        ```

        ### Parameters

        - `genome`: the `Sample genome`, or a GPopulation object, when cloning.
    """

    def __init__(self, genome):
        """
            The GPopulation Class creator
        """

        if isinstance(genome, GPopulation):
            self.oneSelfGenome = genome.oneSelfGenome
            self.internalPop = []
            self.internalPopRaw = []
            self.givenIndividuals = []
            self.popSize = genome.popSize
            self.sortType = genome.sortType
            self.sorted = False
            self.minimax = genome.minimax
            self.scaleMethod = genome.scaleMethod
            self.allSlots = [self.scaleMethod]

            self.internalParams = genome.internalParams
            self.multiProcessing = genome.multiProcessing

            self.statted = False
            self.stats = Statistics()
            return

        logging.debug("New population instance, %s class genomes.", genome.__class__.__name__)
        self.oneSelfGenome = genome
        self.internalPop = []
        self.internalPopRaw = []
        self.givenIndividuals = []
        self.popSize = 0
        self.sortType = Consts.CDefPopSortType
        self.sorted = False
        self.minimax = Consts.CDefPopMinimax
        self.scaleMethod = FunctionSlot("Scale Method")
        self.scaleMethod.set(Consts.CDefPopScale)
        self.allSlots = [self.scaleMethod]

        self.internalParams = {}
        self.multiProcessing = (False, False, None)

        # Statistics
        self.statted = False
        self.stats = Statistics()

    def setMinimax(self, minimax):
        """
            Sets the population minimax

            Example:
            ```pycon
            >>> pop.setMinimax(Consts.minimaxType["maximize"])
            ```

            ### Parameters

            - `minimax`: the minimax type
        """
        self.minimax = minimax

    def __repr__(self):
        """
            Returns the string representation of the population
        """
        ret = "- GPopulation\n"
        ret += "\tPopulation Size:\t %d\n" % (self.popSize,)
        ret += "\tSort Type:\t\t %s\n" % \
               (list(Consts.sortType.keys())[list(Consts.sortType.values()).index(self.sortType)].capitalize(),)
        ret += "\tMinimax Type:\t\t %s\n" % \
               (list(Consts.minimaxType.keys())[list(Consts.minimaxType.values()).index(self.minimax)].capitalize(),)
        for slot in self.allSlots:
            ret += "\t" + slot.__repr__()
        ret += "\n"
        ret += self.stats.__repr__()
        return ret

    def __len__(self):
        """
            Return the length of population
        """
        return len(self.internalPop)

    def __getitem__(self, key):
        """
            Returns the specified individual from population
        """
        return self.internalPop[key]

    def __iter__(self):
        """
            Returns the iterator of the population
        """
        return iter(self.internalPop)

    def __setitem__(self, key, value):
        """
            Set an individual of population
        """
        self.internalPop[key] = value
        self.clearFlags()

    def clearFlags(self):
        """
            Clear the sorted and statted internal flags
        """
        self.sorted = False
        self.statted = False

    def getStatistics(self):
        """
            Return a Statistics class for statistics

            ### Returns

            the `Statistics.Statistics` instance
        """
        self.statistics()
        return self.stats

    def statistics(self):
        """
            Do statistical analysis of population and set 'statted' to True
        """
        if self.statted:
            return
        logging.debug("Running statistical calculations")
        raw_sum = 0

        len_pop = len(self)
        for ind in range(len_pop):
            raw_sum += self[ind].score

        self.stats["rawMax"] = max(self, key=key_raw_score).score
        self.stats["rawMin"] = min(self, key=key_raw_score).score
        self.stats["rawAve"] = raw_sum / float(len_pop)

        tmpvar = 0.0
        for ind in range(len_pop):
            s = self[ind].score - self.stats["rawAve"]
            s *= s
            tmpvar += s

        tmpvar /= float((len(self) - 1))
        try:
            self.stats["rawDev"] = math_sqrt(tmpvar)
        except ValueError:  # TODO test needed
            self.stats["rawDev"] = 0.0

        self.stats["rawVar"] = tmpvar

        self.statted = True

    def bestFitness(self, index=0):
        """
            Return the best scaled fitness individual of population

            ### Parameters

            - `index`: the *index* best individual

            ### Returns

            the individual
        """
        self.sort()
        return self.internalPop[index]

    def worstFitness(self):
        """
            Return the worst scaled fitness individual of the population

            ### Returns

            the individual
        """
        self.sort()
        return self.internalPop[-1]

    def bestRaw(self, index=0):
        """
            Return the best raw score individual of population

            ### Parameters

            - `index`: the *index* best raw individual

            ### Returns

            the individual

            ::: {.callout-note title="Added in version 0.6"}
            The parameter `index`.
            :::
        """
        if self.sortType == Consts.sortType["raw"]:
            return self.internalPop[index]
        else:
            self.sort()
            return self.internalPopRaw[index]

    def worstRaw(self):
        """
            Return the worst raw score individual of population

            ### Returns

            the individual

            ::: {.callout-note title="Added in version 0.6"}
            The parameter `index`.
            :::
        """
        if self.sortType == Consts.sortType["raw"]:
            return self.internalPop[-1]
        else:
            self.sort()
            return self.internalPopRaw[-1]

    def sort(self):
        """
            Sort the population
        """
        if self.sorted:
            return
        rev = (self.minimax == Consts.minimaxType["maximize"])

        if self.sortType == Consts.sortType["raw"]:
            self.internalPop.sort(key=key_raw_score, reverse=rev)
        else:
            self.scale()
            self.internalPop.sort(key=key_fitness_score, reverse=rev)
            self.internalPopRaw = self.internalPop[:]
            self.internalPopRaw.sort(key=key_raw_score, reverse=rev)

        self.sorted = True

    def setPopulationSize(self, size):
        """
            Set the population size

            ### Parameters

            - `size`: the population size
        """
        self.popSize = size

    def setSortType(self, sort_type):
        """
            Sets the sort type

            Example:
            ```pycon
            >>> pop.setSortType(Consts.sortType["scaled"])
            ```

            ### Parameters

            - `sort_type`: the Sort Type
        """
        self.sortType = sort_type

    def setInitialPopulation(self, init_population):
        """
            Add initial population to fill some or all the population

            These individuals keep their genes when the population is initialized.
            The rest is made by the initializator.

            ### Parameters

            - `init_population`: list of individuals, e.g. changed clones of the genome
        """
        self.internalPop = list(init_population)
        self.givenIndividuals = list(init_population)

    def create(self, **args):
        """
            Clone the example genome to fill the population
        """
        self.minimax = args["minimax"]
        if not self.internalPop:
            self.internalPop = [self.oneSelfGenome.clone() for i in range(self.popSize)]
            self.clearFlags()
        else:
            how_many_to_clone = self.popSize - len(self.internalPop)
            new_population = [self.oneSelfGenome.clone() for i in range(how_many_to_clone)]
            self.internalPop = self.internalPop + new_population
            self.clearFlags()

    def __findIndividual(self, individual, end):
        for i in range(end):
            if individual.compare(self.internalPop[i]) == 0:
                return True

    def initialize(self, **args):
        """
            Initialize the individuals of the population, this calls the initialize() of the individuals.
            Those given with `setInitialPopulation` keep their genes.
        """
        logging.debug("Initializing the population")
        given = {id(individual) for individual in self.givenIndividuals}

        if self.oneSelfGenome.getParam("full_diversity", True) and hasattr(self.oneSelfGenome, "compare"):
            for i in range(len(self.internalPop)):
                curr = self.internalPop[i]
                if id(curr) in given:
                    continue
                curr.initialize(**args)
                while self.__findIndividual(curr, i):
                    curr.initialize(**args)
        else:
            for gen in self.internalPop:
                if id(gen) not in given:
                    gen.initialize(**args)
        self.clearFlags()

    def evaluate(self, **args):
        """
            Evaluate all individuals in population, calls the evaluate() method of individuals

            ### Parameters

            - `args`: this params are passed to the evaluation function
        """
        # We have multiprocessing
        if self.multiProcessing[0] and MULTI_PROCESSING:
            logging.debug("Evaluating the population using the multiprocessing method")
            proc_pool = Pool(processes=self.multiProcessing[2])

            # Multiprocessing full_copy parameter
            if self.multiProcessing[1]:
                results = proc_pool.map(multiprocessing_eval_full, self.internalPop)
                proc_pool.close()
                proc_pool.join()
                for i in range(len(self.internalPop)):
                    self.internalPop[i] = results[i]
            else:
                results = proc_pool.map(multiprocessing_eval, self.internalPop)
                proc_pool.close()
                proc_pool.join()
                for individual, score in zip(self.internalPop, results):
                    individual.score = score
        else:
            for ind in self.internalPop:
                ind.evaluate(**args)

        self.clearFlags()

    def scale(self, **args):
        """
            Scale the population using the scaling method

            ### Parameters

            - `args`: this parameter is passed to the scale method
        """
        for it in self.scaleMethod.applyFunctions(self, **args):
            pass

        fit_sum = 0
        for ind in range(len(self)):
            fit_sum += self[ind].fitness

        self.stats["fitMax"] = max(self, key=key_fitness_score).fitness
        self.stats["fitMin"] = min(self, key=key_fitness_score).fitness
        self.stats["fitAve"] = fit_sum / float(len(self))

        self.sorted = False

    def printStats(self):
        """
            Print statistics of the current population
        """
        message = ""
        if self.sortType == Consts.sortType["scaled"]:
            message = "Max/Min/Avg Fitness(Raw) \
            [%(fitMax).2f(%(rawMax).2f)/%(fitMin).2f(%(rawMin).2f)/%(fitAve).2f(%(rawAve).2f)]" % self.stats
        else:
            message = "Max/Min/Avg Raw [%(rawMax).2f/%(rawMin).2f/%(rawAve).2f]" % self.stats
        logging.info(message)
        print(message)
        return message

    def copy(self, pop):
        """
            Copy current population to 'pop'

            ### Parameters

            - `pop`: the destination population

            ::: {.callout-warning}
            this method do not copy the individuals, only the population logic
            :::
        """
        pop.popSize = self.popSize
        pop.sortType = self.sortType
        pop.minimax = self.minimax
        pop.scaleMethod = self.scaleMethod
        pop.internalParams = self.internalParams
        pop.multiProcessing = self.multiProcessing

    def getParam(self, key, nvl=None):
        """
            Gets an internal parameter

            Example:
            ```pycon
            >>> population.getParam("tournamentPool")
            5
            ```

            ### Parameters

            - `key`: the key of param
            - `nvl`: if the key doesn't exist, the nvl will be returned
        """
        return self.internalParams.get(key, nvl)

    def setParams(self, **args):
        """
            Gets an internal parameter

            Example:
            ```pycon
            >>> population.setParams(tournamentPool=5)
            ```

            ### Parameters

            - `args`: parameters to set

            ::: {.callout-note title="Added in version 0.6"}
            The `setParams` method.
            :::
        """
        self.internalParams.update(args)

    def clear(self):
        """
            Remove all individuals from population
        """
        del self.internalPop[:]
        del self.internalPopRaw[:]
        self.clearFlags()

    def clone(self):
        """
            Return a brand-new cloned population
        """
        newpop = GPopulation(self.oneSelfGenome)
        self.copy(newpop)
        return newpop
