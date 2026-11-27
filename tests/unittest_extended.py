import unittest
import warnings
import logging
from io import StringIO
from contextlib import contextmanager

events = []
class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        events.append("class setup")
        cls.addClassCleanup(events.append,"class cleanup")
    @classmethod
    def tearDownClass(cls):
        events.append("class teardown")
    def setUp(self):
        self.addCleanup(events.append, "cleanup")
    def test_a(self):
        with self.assertWarnsRegex(UserWarning, "demo") as caught:
            warnings.warn("demo warning")
        self.assertEqual(str(caught.warning),"demo warning")
        with self.assertLogs("test.logger","INFO") as logs:
            logging.getLogger("test.logger").info("hello %d", 4)
        self.assertEqual(logs.output,["INFO:test.logger:hello 4"])
        with self.assertNoLogs("test.logger","ERROR"):
            logging.getLogger("test.logger").info("ignored")
        for n in range(3):
            with self.subTest(number=n):
                self.assertLess(n,2)
        events.append("subtests done")
    def test_b(self):
        self.assertListEqual([1,2],[1,2])
        self.assertSequenceEqual([1,2],(1,2))
        self.assertMultiLineEqual("a\nb","a\nb")
        self.assertDictEqual({"x":1},{"x":1})
        self.assertSetEqual({1,2},{2,1})
        @contextmanager
        def manager():
            events.append("enter")
            yield "inside"
            events.append("leave")
        self.assertEqual(self.enterContext(manager()),"inside")
        events.append("body")
    @unittest.skip("skip example")
    def test_c(self):
        pass

loader=unittest.TestLoader()
loader.testNamePatterns=["*test_[ab]"]
print(loader.getTestCaseNames(Case))
suite=loader.loadTestsFromTestCase(Case)
print(suite.countTestCases())
result=unittest.TestResult()
suite.run(result)
print(result.testsRun, len(result.failures), len(result.errors), result.wasSuccessful())
print(events)
events.clear()
def functional():
    events.append("function")
case=unittest.FunctionTestCase(functional, setUp=lambda:events.append("setup"), tearDown=lambda:events.append("teardown"), description="function case")
print(case.shortDescription(),case.run().wasSuccessful(),events)
events.clear()
unittest.addModuleCleanup(events.append,"first")
unittest.addModuleCleanup(events.append,"second")
unittest.doModuleCleanups()
print(events)
print(unittest.removeResult(result))
unittest.registerResult(result)
print(unittest.removeResult(result),unittest.removeResult(result))
stream=StringIO()
runner=unittest.TextTestRunner(stream=stream, verbosity=1)
r=runner.run(unittest.TestSuite([unittest.FunctionTestCase(lambda:None)]))
print(r.testsRun, r.wasSuccessful(), "OK" in stream.getvalue())
import sys
failed=loader.loadTestsFromName("no_such_test",sys.modules["__main__"])
r=unittest.TestResult()
failed.run(r)
print(failed.countTestCases(),r.testsRun,len(r.errors),len(loader.errors))
