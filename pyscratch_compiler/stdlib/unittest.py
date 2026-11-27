from inspect import getmembers as _getmembers
import re as _re
import sys as _sys
import time as _time


class SkipTest(Exception):
    pass


class _AssertRaisesContext:
    def __init__(self, expected, case, regex=None):
        self.expected, self.case, self.regex = expected, case, regex

    def __enter__(self):
        return self

    def __exit__(self, kind, value, traceback):
        if kind is None:
            self.case.fail("expected exception was not raised")
        if not issubclass(kind, self.expected):
            return False
        if self.regex is not None and not self.regex.search(str(value)):
            self.case.fail("exception message did not match")
        self.exception = value
        return True


class TestResult:
    def __init__(self, stream=None, descriptions=None, verbosity=None):
        self.testsRun = 0
        self.failures, self.errors, self.skipped = [], [], []
        self.expectedFailures, self.unexpectedSuccesses = [], []
        self.failfast = False
        self.shouldStop = False

    def startTest(self, test):
        self.testsRun += 1

    def stopTest(self, test):
        pass

    def startTestRun(self):
        pass

    def stopTestRun(self):
        pass

    def stop(self):
        self.shouldStop = True

    def addSuccess(self, test):
        pass

    def addError(self, test, err):
        self.errors.append((test, str(err[1])))
        if self.failfast:
            self.stop()

    def addFailure(self, test, err):
        self.failures.append((test, str(err[1])))
        if self.failfast:
            self.stop()

    def addSkip(self, test, reason):
        self.skipped.append((test, reason))

    def addExpectedFailure(self, test, err):
        self.expectedFailures.append((test, str(err[1])))

    def addUnexpectedSuccess(self, test):
        self.unexpectedSuccesses.append(test)
        if self.failfast:
            self.stop()

    def wasSuccessful(self):
        return not (self.failures or self.errors or self.unexpectedSuccesses)


class TestCase:
    failureException = AssertionError
    longMessage = True
    maxDiff = 640

    def __init__(self, methodName="runTest"):
        self._testMethodName = methodName
        self._cleanups = []

    def setUp(self):
        pass

    def tearDown(self):
        pass

    def runTest(self):
        pass

    def id(self):
        return getattr(type(self), "__module__", "__main__") + "." + type(self).__name__ + "." + self._testMethodName

    def countTestCases(self):
        return 1

    def defaultTestResult(self):
        return TestResult()

    def skipTest(self, reason):
        raise SkipTest(reason)

    def addCleanup(self, function, /, *args, **kwargs):
        self._cleanups.append((function, args, kwargs))

    def doCleanups(self):
        while self._cleanups:
            function, args, kwargs = self._cleanups.pop()
            function(*args, **kwargs)
        return True

    def run(self, result=None):
        result = self.defaultTestResult() if result is None else result
        result.startTest(self)
        method = getattr(self, self._testMethodName)
        raw_method = getattr(type(self), self._testMethodName)
        skip_reason = getattr(type(self), "__unittest_skip_why__", None)
        if skip_reason is None:
            skip_reason = getattr(raw_method, "__unittest_skip_why__", None)
        expecting = getattr(type(self), "__unittest_expecting_failure__", False) or getattr(raw_method, "__unittest_expecting_failure__", False)
        success = False
        try:
            if skip_reason is not None:
                raise SkipTest(skip_reason)
            self.setUp()
            try:
                method()
                success = True
            except self.failureException as exc:
                details = (type(exc), exc, None)
                if expecting:
                    result.addExpectedFailure(self, details)
                else:
                    result.addFailure(self, details)
            except SkipTest as exc:
                result.addSkip(self, str(exc))
            except Exception as exc:
                details = (type(exc), exc, None)
                if expecting:
                    result.addExpectedFailure(self, details)
                else:
                    result.addError(self, details)
            finally:
                self.tearDown()
        except SkipTest as exc:
            result.addSkip(self, str(exc))
        except self.failureException as exc:
            success = False
            result.addFailure(self, (type(exc), exc, None))
        except Exception as exc:
            success = False
            result.addError(self, (type(exc), exc, None))
        try:
            self.doCleanups()
        except Exception as exc:
            success = False
            result.addError(self, (type(exc), exc, None))
        if success:
            if expecting:
                result.addUnexpectedSuccess(self)
            else:
                result.addSuccess(self)
        result.stopTest(self)
        return result

    def __call__(self, result=None):
        return self.run(result)

    def fail(self, msg=None):
        raise self.failureException(msg)

    def _check(self, condition, msg, standard):
        if not condition:
            self.fail(standard if msg is None else msg)

    def assertTrue(self, expr, msg=None):
        self._check(expr, msg, repr(expr) + " is not true")

    def assertFalse(self, expr, msg=None):
        self._check(not expr, msg, repr(expr) + " is not false")

    def assertEqual(self, first, second, msg=None):
        self._check(first == second, msg, repr(first) + " != " + repr(second))

    def assertNotEqual(self, first, second, msg=None):
        self._check(first != second, msg, "values are equal")

    def assertIs(self, first, second, msg=None):
        self._check(first is second, msg, "objects are not identical")

    def assertIsNot(self, first, second, msg=None):
        self._check(first is not second, msg, "objects are identical")

    def assertIsNone(self, obj, msg=None):
        self.assertIs(obj, None, msg)

    def assertIsNotNone(self, obj, msg=None):
        self.assertIsNot(obj, None, msg)

    def assertIn(self, member, container, msg=None):
        self._check(member in container, msg, "member not found")

    def assertNotIn(self, member, container, msg=None):
        self._check(member not in container, msg, "unexpected member")

    def assertIsInstance(self, obj, cls, msg=None):
        self._check(isinstance(obj, cls), msg, "object is not an instance of the requested type")

    def assertNotIsInstance(self, obj, cls, msg=None):
        self._check(not isinstance(obj, cls), msg, "unexpected instance type")

    def assertGreater(self, a, b, msg=None):
        self._check(a > b, msg, "first value is not greater")

    def assertGreaterEqual(self, a, b, msg=None):
        self._check(a >= b, msg, "first value is smaller")

    def assertLess(self, a, b, msg=None):
        self._check(a < b, msg, "first value is not smaller")

    def assertLessEqual(self, a, b, msg=None):
        self._check(a <= b, msg, "first value is greater")

    def assertAlmostEqual(self, first, second, places=None, msg=None, delta=None):
        if first == second:
            return
        if places is not None and delta is not None:
            raise TypeError("specify delta or places")
        difference = abs(first - second)
        self._check(difference <= delta if delta is not None else round(difference, 7 if places is None else places) == 0,
                    msg, "values are not approximately equal")

    def assertNotAlmostEqual(self, first, second, places=None, msg=None, delta=None):
        difference = abs(first - second)
        self._check(difference > delta if delta is not None else round(difference, 7 if places is None else places) != 0,
                    msg, "values are approximately equal")

    def assertCountEqual(self, first, second, msg=None):
        remaining = list(second)
        for item in first:
            if item not in remaining:
                self.fail(msg if msg is not None else "element counts differ")
            remaining.pop(remaining.index(item))
        self._check(not remaining, msg, "element counts differ")

    def assertRegex(self, text, expected_regex, msg=None):
        pattern = _re.compile(expected_regex) if isinstance(expected_regex, str) else expected_regex
        self._check(pattern.search(text), msg, "pattern did not match")

    def assertNotRegex(self, text, unexpected_regex, msg=None):
        pattern = _re.compile(unexpected_regex) if isinstance(unexpected_regex, str) else unexpected_regex
        self._check(not pattern.search(text), msg, "pattern matched")

    def assertRaises(self, expected_exception, *args, **kwargs):
        context = _AssertRaisesContext(expected_exception, self)
        if not args:
            return context
        with context:
            args[0](*args[1:], **kwargs)

    def assertRaisesRegex(self, expected_exception, expected_regex, *args, **kwargs):
        context = _AssertRaisesContext(expected_exception, self, _re.compile(expected_regex))
        if not args:
            return context
        with context:
            args[0](*args[1:], **kwargs)

    assertListEqual = assertEqual
    assertTupleEqual = assertEqual
    assertDictEqual = assertEqual
    assertSetEqual = assertEqual
    assertSequenceEqual = assertEqual


class TestSuite:
    def __init__(self, tests=()):
        self._tests = list(tests)

    def addTest(self, test):
        if not callable(test):
            raise TypeError("test must be callable")
        self._tests.append(test)

    def addTests(self, tests):
        for test in tests:
            self.addTest(test)

    def __iter__(self):
        return iter(self._tests)

    def countTestCases(self):
        return sum(test.countTestCases() for test in self._tests)

    def run(self, result, debug=False):
        for test in self._tests:
            if result.shouldStop:
                break
            test(result)
        return result

    def __call__(self, result):
        return self.run(result)


BaseTestSuite = TestSuite


class TestLoader:
    testMethodPrefix = "test"
    suiteClass = TestSuite
    testNamePatterns = None

    def getTestCaseNames(self, testCaseClass):
        return [name for name, value in _getmembers(testCaseClass)
                if name.startswith(self.testMethodPrefix) and callable(value)]

    def loadTestsFromTestCase(self, testCaseClass):
        names = self.getTestCaseNames(testCaseClass)
        return self.suiteClass(testCaseClass(name) for name in names)


defaultTestLoader = TestLoader()


def makeSuite(testCaseClass, prefix="test", sortUsing=None, suiteClass=TestSuite):
    loader = TestLoader()
    loader.testMethodPrefix, loader.suiteClass = prefix, suiteClass
    return loader.loadTestsFromTestCase(testCaseClass)


def skip(reason):
    def decorate(test):
        test.__unittest_skip__ = True
        test.__unittest_skip_why__ = reason
        return test
    return decorate


def skipIf(condition, reason):
    return skip(reason) if condition else lambda test: test


def skipUnless(condition, reason):
    return skipIf(not condition, reason)


def expectedFailure(test):
    test.__unittest_expecting_failure__ = True
    return test


class TextTestRunner:
    def __init__(self, stream=None, descriptions=True, verbosity=1, failfast=False, buffer=False, resultclass=None,
                 warnings=None, *, tb_locals=False, durations=None):
        self.stream = _sys.stdout if stream is None else stream
        self.verbosity, self.descriptions = verbosity, descriptions
        self.failfast = failfast
        self.resultclass = TestResult if resultclass is None else resultclass

    def run(self, test):
        result = self.resultclass(self.stream, self.descriptions, self.verbosity)
        result.failfast = self.failfast
        result.startTestRun()
        start = _time.perf_counter()
        try:
            test(result)
        finally:
            result.stopTestRun()
        elapsed = _time.perf_counter() - start
        self.stream.write("Ran " + str(result.testsRun) + " tests in " + str(round(elapsed, 3)) + "s\n")
        self.stream.write("OK\n" if result.wasSuccessful() else "FAILED\n")
        return result
