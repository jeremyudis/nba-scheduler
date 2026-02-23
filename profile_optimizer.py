"""Profile script to measure optimizer performance."""

import cProfile
import pstats
import time
from io import StringIO

from nba_scheduler.data import load_arena_locations
from nba_scheduler.ingest import load_schedule
from nba_scheduler.optimizer import optimize_schedule_local_search


def profile_optimizer():
    """Profile the optimizer to identify hot paths."""
    print("Loading schedule and locations...")
    schedule = load_schedule("2025-26")
    locations = load_arena_locations()
    print(f"Loaded {len(schedule)} games for {len(locations)} teams\n")

    # First, run a quick benchmark without profiling
    print("Running quick benchmark (5 seconds)...")
    start = time.time()
    result = optimize_schedule_local_search(
        schedule,
        locations,
        runtime_seconds=5,
        random_seed=42,
    )
    elapsed = time.time() - start

    swaps_per_sec = result["attempted_swaps"] / elapsed
    print(f"  Attempted swaps: {result['attempted_swaps']:,}")
    print(f"  Accepted swaps:  {result['accepted_swaps']:,}")
    print(f"  Swaps/second:    {swaps_per_sec:,.0f}")
    print(f"  Elapsed:         {elapsed:.2f}s")
    print(f"  Baseline score:  {result['baseline_score']}")
    print(f"  Best score:      {result['best_score']}")

    # Now profile a longer run
    print("\nProfiling optimizer (20 seconds)...")
    profiler = cProfile.Profile()
    profiler.enable()

    result = optimize_schedule_local_search(
        schedule,
        locations,
        runtime_seconds=20,
        random_seed=42,
    )

    profiler.disable()

    # Print profiling results
    print("\nProfile Results (top 30 by cumulative time):")
    print("=" * 100)
    s = StringIO()
    ps = pstats.Stats(profiler, stream=s)
    ps.strip_dirs()
    ps.sort_stats('cumulative')
    ps.print_stats(30)
    print(s.getvalue())

    print("\nProfile Results (top 30 by total time):")
    print("=" * 100)
    s = StringIO()
    ps = pstats.Stats(profiler, stream=s)
    ps.strip_dirs()
    ps.sort_stats('tottime')
    ps.print_stats(30)
    print(s.getvalue())

    # Final performance summary
    elapsed = result["elapsed_seconds"]
    swaps_per_sec = result["attempted_swaps"] / elapsed
    print("\nFinal Performance Summary:")
    print("=" * 100)
    print(f"  Attempted swaps: {result['attempted_swaps']:,}")
    print(f"  Accepted swaps:  {result['accepted_swaps']:,}")
    print(f"  Swaps/second:    {swaps_per_sec:,.0f}")
    print(f"  Elapsed:         {elapsed:.2f}s")

    # Check if we need to optimize
    if swaps_per_sec < 100:
        print("\n⚠️  WARNING: Performance is very slow (<100 swaps/sec)")
        print("   Optimization is strongly recommended!")
    elif swaps_per_sec < 500:
        print("\n⚠️  Note: Performance is acceptable but could be improved")
    else:
        print("\n✓ Performance looks good (>500 swaps/sec)")


if __name__ == "__main__":
    profile_optimizer()
