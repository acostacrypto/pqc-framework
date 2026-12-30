"""Measure signature operations using an existing liboqs binding.

Durations include Python binding overhead, but exclude object construction,
input preparation, result validation, and resource cleanup.
"""

from time import perf_counter_ns


def benchmark_signature(
    factory, algorithm, operation, repetitions, warmup=0, clock=perf_counter_ns,
    message=b"PQC benchmark message",
):
    """Return individual durations in nanoseconds after validating each result.

    ``factory`` constructs context-managed signature instances, such as
    ``oqs.Signature``. The fixed, non-secret message must be recorded when
    comparing results. Warmups execute the same checks but are discarded.
    """
    if operation not in ("keygen", "sign", "verify"):
        raise ValueError(f"unsupported signature operation: {operation}")
    if repetitions < 1 or warmup < 0:
        raise ValueError("repetitions must be positive and warmup non-negative")
    if not isinstance(message, bytes):
        raise ValueError("message must be bytes")

    observations = []
    for iteration in range(warmup + repetitions):
        with factory(algorithm) as signer:
            if operation == "keygen":
                start = clock()
                public_key = signer.generate_keypair()
                duration = clock() - start
                signature = signer.sign(message)
                valid = signer.verify(message, signature, public_key)
            else:
                public_key = signer.generate_keypair()
                if operation == "sign":
                    start = clock()
                    signature = signer.sign(message)
                    duration = clock() - start
                    valid = signer.verify(message, signature, public_key)
                else:
                    signature = signer.sign(message)
                    start = clock()
                    valid = signer.verify(message, signature, public_key)
                    duration = clock() - start

            if not valid:
                raise RuntimeError(f"signature validation failed: {algorithm} {operation}")
            if duration < 0:
                raise RuntimeError("monotonic clock moved backwards")
            if iteration >= warmup:
                observations.append(duration)
    return observations
