import os
import random
import threading
from multiprocessing import active_children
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

    def test_no_pool_is_left_after_the_last_result(self):
        """next() does not run the generator to its end, so the pool must be closed before the last result"""
        threads = threading.active_count()
        results = run_parallel(seeded_draws, [(seed, 2) for seed in range(6)], workers=2)
        draws = [next(results)[0] for _ in range(6)]
        self.assertEqual(draws, [seeded_draws(seed, 2)[0] for seed in range(6)])
        self.assertEqual(threading.active_count(), threads)
        self.assertEqual(active_children(), [])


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

    def assert_no_pool_left(self, threads):
        """A pool that still runs can lock up the workers of the next pool, because they are forked from this process"""
        self.assertEqual(threading.active_count(), threads)
        self.assertEqual(active_children(), [])

    def test_no_pool_is_left_after_stopping_early_or_a_failed_task(self):
        threads = threading.active_count()
        for _ in range(5):
            results = run_parallel_as_completed(seeded_draws, [(seed, 2) for seed in range(20)], workers=2)
            next(results)
            results.close()
            self.assert_no_pool_left(threads)
            with self.assertRaises(TypeError):
                list(run_parallel_as_completed(seeded_draws, [(1, 2), (1, "two"), (3, 2)], workers=2))
            self.assert_no_pool_left(threads)
