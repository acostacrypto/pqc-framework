import unittest

from pqc_framework.signature import benchmark_signature


class FakeSignature:
    events = []
    valid = True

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

    def sign(self, message):
        self.events.append("sign")
        assert message == b"message"
        return b"signature"

    def verify(self, message, signature, public):
        self.events.append("verify")
        assert (message, signature, public) == (b"message", b"signature", b"public")
        return self.valid


class SignatureBenchmarkTests(unittest.TestCase):
    def setUp(self):
        FakeSignature.events = []
        FakeSignature.valid = True

    def test_operations_are_timed_separately_and_warmups_discarded(self):
        for operation in ("keygen", "sign", "verify"):
            with self.subTest(operation=operation):
                FakeSignature.events = []
                ticks = iter((10, 15, 20, 27, 30, 39))

                def clock():
                    FakeSignature.events.append("clock")
                    return next(ticks)

                result = benchmark_signature(
                    FakeSignature, "example", operation, 2, 1, clock, b"message"
                )
                self.assertEqual(result, [7, 9])
                events = FakeSignature.events
                self.assertEqual(events.count("enter"), 3)
                self.assertEqual(events.count("exit"), 3)
                self.assertEqual(events.count("verify"), 3)
                for index in [i for i, event in enumerate(events) if event == "clock"][::2]:
                    self.assertEqual(events[index + 1:index + 3], [operation, "clock"])

    def test_failed_verification_aborts_and_releases_resources(self):
        FakeSignature.valid = False
        for operation in ("keygen", "sign", "verify"):
            with self.subTest(operation=operation):
                FakeSignature.events = []
                with self.assertRaisesRegex(RuntimeError, "validation failed"):
                    benchmark_signature(
                        FakeSignature, "example", operation, 1,
                        clock=lambda: 0, message=b"message",
                    )
                self.assertEqual(FakeSignature.events.count("exit"), 1)

    def test_invalid_arguments_are_rejected(self):
        for operation, repetitions, warmup, message in [
            ("encaps", 1, 0, b"message"),
            ("keygen", 0, 0, b"message"),
            ("sign", 1, -1, b"message"),
            ("sign", 1, 0, "not bytes"),
        ]:
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                benchmark_signature(
                    FakeSignature, "example", operation, repetitions, warmup, message=message
                )

    def test_backwards_clock_is_rejected(self):
        ticks = iter((10, 9))
        with self.assertRaisesRegex(RuntimeError, "clock"):
            benchmark_signature(
                FakeSignature, "example", "keygen", 1,
                clock=lambda: next(ticks), message=b"message",
            )


if __name__ == "__main__":
    unittest.main()
