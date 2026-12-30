import unittest

from pqc_framework.kem import benchmark_kem


class FakeKEM:
    events = []
    bad_secret = False

    def __init__(self, algorithm):
        self.algorithm = algorithm

    def __enter__(self):
        self.events.append("enter")
        return self

    def __exit__(self, *_args):
        self.events.append("exit")

    def generate_keypair(self):
        self.events.append("keygen")
        return b"public"

    def encap_secret(self, public):
        self.events.append("encaps")
        assert public == b"public"
        return b"ciphertext", b"secret"

    def decap_secret(self, ciphertext):
        self.events.append("decaps")
        assert ciphertext == b"ciphertext"
        return b"wrong" if self.bad_secret else b"secret"


class KEMBenchmarkTests(unittest.TestCase):
    def setUp(self):
        FakeKEM.events = []
        FakeKEM.bad_secret = False

    def test_each_operation_is_timed_separately_and_warmups_discarded(self):
        for operation in ("keygen", "encaps", "decaps"):
            with self.subTest(operation=operation):
                FakeKEM.events = []
                ticks = iter((10, 15, 20, 27, 30, 39))

                def clock():
                    FakeKEM.events.append("clock")
                    return next(ticks)

                result = benchmark_kem(FakeKEM, "example", operation, 2, 1, clock)
                self.assertEqual(result, [7, 9])
                events = FakeKEM.events
                self.assertEqual(events.count("enter"), 6)
                self.assertEqual(events.count("exit"), 6)
                self.assertEqual(events.count(operation), 3)
                for index in [i for i, event in enumerate(events) if event == "clock"][::2]:
                    self.assertEqual(events[index + 1:index + 3], [operation, "clock"])

    def test_failed_validation_aborts_and_releases_resources(self):
        FakeKEM.bad_secret = True
        with self.assertRaisesRegex(RuntimeError, "validation failed"):
            benchmark_kem(FakeKEM, "example", "decaps", 1, clock=lambda: 0)
        self.assertEqual(FakeKEM.events.count("exit"), 2)

    def test_invalid_arguments_are_rejected(self):
        for operation, repetitions, warmup in [
            ("sign", 1, 0), ("keygen", 0, 0), ("encaps", 1, -1),
        ]:
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                benchmark_kem(FakeKEM, "example", operation, repetitions, warmup)

    def test_backwards_clock_is_rejected(self):
        ticks = iter((10, 9))
        with self.assertRaisesRegex(RuntimeError, "clock"):
            benchmark_kem(FakeKEM, "example", "keygen", 1, clock=lambda: next(ticks))


if __name__ == "__main__":
    unittest.main()
