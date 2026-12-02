"""Run independent experiment runs (seeds, configurations, datasets) in parallel processes.

A GA run is single-threaded Python, so independent runs scale with the number of CPU cores when every run gets its own process.
Each run must be a self-contained task: a top-level function plus picklable arguments that include everything the run depends on (seed, generations, ...), and the function must seed ``random`` itself.
Then the results do not depend on which process runs a task, and they equal a sequential run.

Typical use::

    tasks = [(dataset, configuration, seed) for dataset in datasets for configuration in configurations
             for seed in seeds]
    for task, result in zip(tasks, run_parallel(run_one, tasks)):
        print(task, result)

The calling script needs the usual ``if __name__ == "__main__":`` guard (worker processes may import it).
"""  # noqa: E501

import os
from concurrent.futures import ProcessPoolExecutor, as_completed

__all__ = ["default_workers", "run_parallel", "run_parallel_as_completed"]


def default_workers():
    """Return the number of worker processes to use by default: the number of CPU cores available to us."""
    if hasattr(os, "sched_getaffinity"):
        return len(os.sched_getaffinity(0)) or 1
    return os.cpu_count() or 1


def run_parallel(function, tasks, workers=None):
    """Yield ``function(*task)`` for every task, in task order, computed in up to ``workers`` processes.

    ``workers=None`` uses :func:`default_workers`; ``workers=1`` (or a single task) runs in the calling process, which is handy for debugging and profiling.
    Results are yielded as soon as they and all earlier ones are done.
    """  # noqa: E501
    tasks = [tuple(task) for task in tasks]
    workers = min(workers or default_workers(), len(tasks))
    if workers <= 1:
        for task in tasks:
            yield function(*task)
        return
    with ProcessPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(function, *task) for task in tasks]
        for future in futures:
            yield future.result()


def run_parallel_as_completed(function, tasks, workers=None):
    """Yield ``(task, function(*task))`` for every task as soon as it is done, computed in up to ``workers`` processes.

    Unlike :func:`run_parallel`, a finished result is not held back by an earlier, slower task, so a caller that saves every result at once (e.g. to resume after an interruption) loses no finished work.
    ``workers=None`` uses :func:`default_workers`; ``workers=1`` (or a single task) runs in the calling process, in task order.
    """  # noqa: E501
    tasks = [tuple(task) for task in tasks]
    workers = min(workers or default_workers(), len(tasks))
    if workers <= 1:
        for task in tasks:
            yield task, function(*task)
        return
    executor = ProcessPoolExecutor(max_workers=workers)
    try:
        futures = {executor.submit(function, *task): task for task in tasks}
        for future in as_completed(futures):
            yield futures[future], future.result()
    except BaseException:
        # interrupted (Ctrl+C) or a task failed: drop the queued tasks instead of running them all first
        executor.shutdown(wait=False, cancel_futures=True)
        raise
    executor.shutdown()
