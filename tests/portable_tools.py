import io
import logging
import warnings
import unittest

stream = io.StringIO()
logging.basicConfig(level=logging.INFO, stream=stream, format="%(levelname)s:%(name)s:%(message)s", force=True)
logger = logging.getLogger("contest.graph")
logger.debug("hidden")
logger.info("visited %d nodes: %s", 5, "ok")
logger.warning("weight %04d", 7)
adapter = logging.LoggerAdapter(logger, {"tag": "test"})
logger.addFilter(logging.Filter("contest"))
adapter.error("total %.2f", 12.5)
print(stream.getvalue(), end="")
print(logging.getLevelName(logging.ERROR), logging.getLevelName("INFO"), logger.isEnabledFor(logging.DEBUG))
logging.disable(logging.CRITICAL)
print(logger.isEnabledFor(logging.ERROR))
logging.disable(logging.NOTSET)

with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    warnings.warn("one")
    warnings.warn("two", RuntimeWarning)
    warnings.simplefilter("ignore", DeprecationWarning)
    warnings.warn("ignored", DeprecationWarning)
print([(type(w.message).__name__, str(w.message)) for w in caught])
with warnings.catch_warnings():
    warnings.simplefilter("error", UserWarning)
    try:
        warnings.warn("raised")
    except UserWarning:
        print("warning raised")
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("once")
    warnings.warn_explicit("repeat", UserWarning, "sample.py", 1)
    warnings.warn_explicit("repeat", UserWarning, "sample.py", 2)
print(len(caught))

class Example(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(sum([1, 2, 3]), 6)
        self.assertAlmostEqual(0.1 + 0.2, 0.3)
        self.assertCountEqual([2, 1, 2], [2, 2, 1])
        with self.assertRaises(ValueError):
            int("bad")
        self.assertRegex("scratch 12", r"\d+")

    def test_fails(self):
        self.assertTrue(False)

    @unittest.skip("later")
    def test_skip(self):
        self.fail()

    @unittest.expectedFailure
    def test_expected(self):
        self.assertEqual(1, 2)

suite = unittest.defaultTestLoader.loadTestsFromTestCase(Example)
print(suite.countTestCases())
result = unittest.TestResult()
suite.run(result)
print(result.testsRun, len(result.failures), len(result.errors), len(result.skipped), len(result.expectedFailures), result.wasSuccessful())
