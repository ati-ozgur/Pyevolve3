import os
import random
from unittest import TestCase

from pyevolve.planning.parallel import default_workers, run_parallel, run_parallel_as_completed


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


class RunParallelAsCompletedTestCase(TestCase):
    def test_every_task_once_with_its_result(self):
        tasks = [(seed, 5) for seed in range(12)]
        expected = {task: seeded_draws(*task)[0] for task in tasks}
        for workers in (1, 4):
            results = list(run_parallel_as_completed(seeded_draws, tasks, workers=workers))
            self.assertEqual(sorted(task for task, _ in results), tasks)
            self.assertEqual({task: draws for task, (draws, _) in results}, expected)
        sequential = list(run_parallel_as_completed(seeded_draws, tasks, workers=1))
        self.assertEqual([task for task, _ in sequential], tasks)  # one worker: task order, in this process
        self.assertEqual({pid for _, (_, pid) in sequential}, {os.getpid()})

    def test_empty_and_stopping_early(self):
        self.assertEqual(list(run_parallel_as_completed(seeded_draws, [])), [])
        results = run_parallel_as_completed(seeded_draws, [(seed, 2) for seed in range(20)], workers=2)
        next(results)
        results.close()  # the queued tasks are dropped
