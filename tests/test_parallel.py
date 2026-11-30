import os
import random
from unittest import TestCase

from pyevolve.planning.parallel import default_workers, run_parallel


def seeded_draws(seed, count):
    """A task that seeds ``random`` itself, like a GA run; returns its draws and the process id."""
    random.seed(seed)
    return [random.random() for _ in range(count)], os.getpid()


class RunParallelTestCase(TestCase):
    def test_results_in_task_order_and_equal_to_sequential(self):
        tasks = [(seed, 5) for seed in range(12)]
        sequential = list(run_parallel(seeded_draws, tasks, workers=1))
        parallel = list(run_parallel(seeded_draws, tasks, workers=4))
        self.assertEqual([draws for draws, _ in parallel], [draws for draws, _ in sequential])
        self.assertEqual({pid for _, pid in sequential}, {os.getpid()})  # workers=1 stays in this process
        self.assertNotIn(os.getpid(), {pid for _, pid in parallel})

    def test_single_task_and_empty(self):
        self.assertEqual([draws for draws, _ in run_parallel(seeded_draws, [(1, 2)])],
                         [seeded_draws(1, 2)[0]])
        self.assertEqual(list(run_parallel(seeded_draws, [])), [])
        self.assertGreaterEqual(default_workers(), 1)
