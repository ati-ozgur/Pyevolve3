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
Finish one call before you start the next one, e.g. with ``list(...)``: two pools at the same time can hang on Linux, because new workers are forked from a process with running threads.
"""  # noqa: E501

import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

__all__ = ["default_workers", "run_parallel", "run_parallel_as_completed"]


def default_workers():
    """Return the number of worker processes to use by default: the number of CPU cores available to us.

    It is 1 in a web browser (WebAssembly), which cannot start processes.
    """
    if sys.platform == "emscripten":
        return 1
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
        for future in futures[:-1]:
            yield future.result()
        last_result = futures[-1].result()
    # The pool is closed before the last result, so a caller that takes one result per task leaves no pool behind.
    yield last_result


def run_parallel_as_completed(function, tasks, workers=None):
    """Yield ``(task, function(*task))`` for every task as soon as it is done, computed in up to ``workers`` processes.

    Unlike :func:`run_parallel`, a finished result is not held back by an earlier, slower task, so a caller that saves every result at once (e.g. to resume after an interruption) loses no finished work.
    ``workers=None`` uses :func:`default_workers`; ``workers=1`` (or a single task) runs in the calling process, in task order.
    If the caller stops early or a task fails, the queued tasks are dropped, and the call returns when the tasks that already run are done.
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
        # Stopped early, interrupted (Ctrl+C) or a task failed: drop the queued tasks instead of running them all first.
        # Wait for the running ones: workers that are forked while the threads of this pool still run can hang forever.
        executor.shutdown(wait=True, cancel_futures=True)
        raise
    executor.shutdown()
