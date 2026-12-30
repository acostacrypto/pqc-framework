"""Measure KEM operations using an existing liboqs binding.

Durations include Python binding overhead, but not object construction,
preparation, correctness checks, or resource cleanup.
"""

from contextlib import ExitStack
from hmac import compare_digest
from time import perf_counter_ns


def benchmark_kem(factory, algorithm, operation, repetitions, warmup=0, clock=perf_counter_ns):
    """Return measured durations in nanoseconds, failing on incorrect round trips.

    ``factory`` constructs context-managed KEM instances (e.g.
    ``oqs.KeyEncapsulation``). Warmup iterations execute the same checks but
    are not returned. A failed operation or validation aborts the run.
    """
    if operation not in ("keygen", "encaps", "decaps"):
        raise ValueError(f"unsupported KEM operation: {operation}")
    if repetitions < 1 or warmup < 0:
        raise ValueError("repetitions must be positive and warmup non-negative")

    observations = []
    for iteration in range(warmup + repetitions):
        with ExitStack() as stack:
            receiver = stack.enter_context(factory(algorithm))
            sender = stack.enter_context(factory(algorithm))

            if operation == "keygen":
                start = clock()
                public_key = receiver.generate_keypair()
                duration = clock() - start
                ciphertext, expected = sender.encap_secret(public_key)
                actual = receiver.decap_secret(ciphertext)
            else:
                public_key = receiver.generate_keypair()
                if operation == "encaps":
                    start = clock()
                    ciphertext, expected = sender.encap_secret(public_key)
                    duration = clock() - start
                    actual = receiver.decap_secret(ciphertext)
                else:
                    ciphertext, expected = sender.encap_secret(public_key)
                    start = clock()
                    actual = receiver.decap_secret(ciphertext)
                    duration = clock() - start

            if not compare_digest(expected, actual):
                raise RuntimeError(f"KEM round-trip validation failed: {algorithm} {operation}")
            if duration < 0:
                raise RuntimeError("monotonic clock moved backwards")
            if iteration >= warmup:
                observations.append(duration)
    return observations
