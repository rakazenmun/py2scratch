from _reflection_members import getmembers as _getmembers
import re as _re
import sys as _sys
import time as _time
import warnings as _warnings
from fnmatch import fnmatchcase as _match_name
from functools import cmp_to_key as _cmp_to_key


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


class _AssertWarnsContext:
    def __init__(self, expected, case, regex=None):
        self.expected, self.case, self.regex = expected, case, regex

    def __enter__(self):
        self.manager = _warnings.catch_warnings(record=True)
        self.records = self.manager.__enter__()
        _warnings.simplefilter("always", self.expected)
        return self

    def __exit__(self, kind, value, tb):
        self.manager.__exit__(kind, value, tb)
        if kind is not None:
            return False
        for record in self.records:
            if isinstance(record.message, self.expected) and (self.regex is None or self.regex.search(str(record.message))):
                self.warning, self.filename, self.lineno = record.message, record.filename, record.lineno
                return False
        self.case.fail("expected warning was not emitted")


class _LogWatcher:
    def __init__(self):
        self.records = []
        self.output = []


class _AssertLogsContext:
    def __init__(self, case, logger, level, no_logs):
        self.case, self.logger, self.level, self.no_logs = case, logger, level, no_logs

    def __enter__(self):
        import logging
        logger = self.logger if isinstance(self.logger, logging.Logger) else logging.getLogger(self.logger)
        watcher = _LogWatcher()

        class Capture(logging.Handler):
            def emit(self, record):
                watcher.records.append(record)
                watcher.output.append(self.format(record))

        handler = Capture()
        handler.setLevel(self.level or logging.INFO)
        handler.setFormatter(logging.Formatter("%(levelname)s:%(name)s:%(message)s"))
        self.logger = logger
        self.old_handlers, self.old_level, self.old_propagate = logger.handlers, logger.level, logger.propagate
        logger.handlers = [handler]
        logger.setLevel(self.level or logging.INFO)
        logger.propagate = False
        self.watcher = watcher
        return None if self.no_logs else watcher

    def __exit__(self, kind, value, tb):
        self.logger.handlers = self.old_handlers
        self.logger.setLevel(self.old_level)
        self.logger.propagate = self.old_propagate
        if kind is not None:
            return False
        if self.no_logs and self.watcher.records:
            self.case.fail("unexpected logs: " + repr(self.watcher.output))
        if not self.no_logs and not self.watcher.records:
            self.case.fail("no logs of the requested level were captured")


class _SubTest:
    def __init__(self, case, msg, params):
        self.test_case, self.msg, self.params = case, msg, params

    def __str__(self):
        text = "" if self.msg is None else "[" + str(self.msg) + "]"
        if self.params:
            text += (" " if text else "") + "(" + ", ".join(k + "=" + repr(v) for k, v in self.params.items()) + ")"
        return str(self.test_case) + " " + (text or "(<subtest>)")

    def id(self):
        return self.test_case.id() + " " + str(self.params)

    def countTestCases(self):
        return 1


class _StopTest(Exception):
    pass


class _SubTestContext:
    def __init__(self, case, msg, params):
        self.case, self.msg, self.params = case, msg, params

    def __enter__(self):
        previous = self.case._subtest
        self.previous = previous
        params = {} if previous is None else dict(previous.params)
        params.update(self.params)
        self.subtest = _SubTest(self.case, self.msg, params)
        self.case._subtest = self.subtest

    def __exit__(self, kind, value, tb):
        self.case._subtest = self.previous
        result = self.case._result
        if result is None or kind is KeyboardInterrupt or kind is _StopTest:
            return False
        if kind is not None:
            self.case._subtest_failed = True
            if issubclass(kind, SkipTest):
                result.addSkip(self.subtest, str(value))
            else:
                result.addSubTest(self.case, self.subtest, (kind, value, tb))
            if result.failfast:
                raise _StopTest()
            return True
        result.addSubTest(self.case, self.subtest, None)
        return False


class TestResult:
    def __init__(self, stream=None, descriptions=None, verbosity=None):
        self.testsRun = 0
        self.failures, self.errors, self.skipped = [], [], []
        self.expectedFailures, self.unexpectedSuccesses = [], []
        self.failfast = False
        self.shouldStop = False
        self.buffer = False
        self.tb_locals = False
        self.collectedDurations = []

    def addDuration(self, test, elapsed):
        self.collectedDurations.append((str(test), elapsed))

    def addSubTest(self, test, subtest, err):
        if err is not None:
            if issubclass(err[0], test.failureException):
                self.addFailure(subtest, err)
            else:
                self.addError(subtest, err)

    def startTest(self, test):
        self.testsRun += 1
        if self.buffer:
            from io import StringIO
            self._original_stdout, self._original_stderr = _sys.stdout, _sys.stderr
            self._stdout_buffer, self._stderr_buffer = StringIO(), StringIO()
            _sys.stdout, _sys.stderr = self._stdout_buffer, self._stderr_buffer

    def stopTest(self, test):
        if self.buffer:
            _sys.stdout, _sys.stderr = self._original_stdout, self._original_stderr

    def _details(self, err):
        text = str(err[1])
        if self.buffer:
            stdout, stderr = self._stdout_buffer.getvalue(), self._stderr_buffer.getvalue()
            if stdout:
                text += "\nStdout:\n" + stdout
            if stderr:
                text += "\nStderr:\n" + stderr
        return text

    def startTestRun(self):
        pass

    def stopTestRun(self):
        pass

    def stop(self):
        self.shouldStop = True

    def addSuccess(self, test):
        pass

    def addError(self, test, err):
        self.errors.append((test, self._details(err)))
        if self.failfast:
            self.stop()

    def addFailure(self, test, err):
        self.failures.append((test, self._details(err)))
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


_module_cleanups = []
_class_cleanups = {}


def addModuleCleanup(function, /, *args, **kwargs):
    _module_cleanups.append((function, args, kwargs))


def doModuleCleanups():
    errors = []
    while _module_cleanups:
        function, args, kwargs = _module_cleanups.pop()
        try:
            function(*args, **kwargs)
        except Exception as error:
            errors.append(error)
    if errors:
        raise errors[0]


def enterModuleContext(cm):
    result = cm.__enter__()
    addModuleCleanup(cm.__exit__, None, None, None)
    return result


class TestCase:
    failureException = AssertionError
    longMessage = True
    maxDiff = 640

    def __init__(self, methodName="runTest"):
        self._testMethodName = methodName
        self._cleanups = []
        self._type_equality_funcs = {}
        self._result = None
        self._subtest = None
        self._subtest_failed = False
        if methodName != "runTest" and not hasattr(self, methodName):
            raise ValueError("no such test method: " + methodName)

    def __str__(self):
        return self._testMethodName + " (" + self.id().rsplit(".", 1)[0] + "." + self._testMethodName + ")"

    def __repr__(self):
        return "<" + self.id().rsplit(".", 1)[0] + " testMethod=" + self._testMethodName + ">"

    def shortDescription(self):
        doc = getattr(getattr(self, self._testMethodName), "__doc__", None)
        return doc.strip().splitlines()[0].strip() if doc else None

    @classmethod
    def setUpClass(cls):
        pass

    @classmethod
    def tearDownClass(cls):
        pass

    @classmethod
    def addClassCleanup(cls, function, /, *args, **kwargs):
        _class_cleanups.setdefault(cls, []).append((function, args, kwargs))

    @classmethod
    def enterClassContext(cls, cm):
        result = cm.__enter__()
        cls.addClassCleanup(cm.__exit__, None, None, None)
        return result

    @classmethod
    def doClassCleanups(cls):
        cleanups = _class_cleanups.pop(cls, [])
        cls.tearDown_exceptions = []
        while cleanups:
            function, args, kwargs = cleanups.pop()
            try:
                function(*args, **kwargs)
            except Exception as error:
                cls.tearDown_exceptions.append((type(error), error, None))

    def enterContext(self, cm):
        result = cm.__enter__()
        self.addCleanup(cm.__exit__, None, None, None)
        return result

    def subTest(self, msg=None, **params):
        return _SubTestContext(self, msg, params)

    def addTypeEqualityFunc(self, typeobj, function):
        self._type_equality_funcs[typeobj] = function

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
        errors = []
        while self._cleanups:
            function, args, kwargs = self._cleanups.pop()
            try:
                function(*args, **kwargs)
            except Exception as error:
                if self._result is not None:
                    self._result.addError(self, (type(error), error, None))
                errors.append(error)
        if errors and self._result is None:
            raise errors[0]
        return not errors

    def run(self, result=None):
        own_result = result is None
        result = self.defaultTestResult() if own_result else result
        if own_result:
            result.startTestRun()
        self._result = result
        self._subtest_failed = False
        result.startTest(self)
        method = getattr(self, self._testMethodName)
        raw_method = getattr(type(self), self._testMethodName, method)
        skip_reason = getattr(type(self), "__unittest_skip_why__", None)
        if skip_reason is None:
            skip_reason = getattr(raw_method, "__unittest_skip_why__", None)
        expecting = getattr(type(self), "__unittest_expecting_failure__", False) or getattr(raw_method, "__unittest_expecting_failure__", False)
        success = False
        start = _time.perf_counter()
        try:
            if skip_reason is not None:
                raise SkipTest(skip_reason)
            self.setUp()
            try:
                method()
                success = not self._subtest_failed
            except _StopTest:
                success = False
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
            success = False
        except self.failureException as exc:
            success = False
            result.addFailure(self, (type(exc), exc, None))
        except Exception as exc:
            success = False
            result.addError(self, (type(exc), exc, None))
        try:
            if not self.doCleanups():
                success = False
            if success:
                if expecting:
                    result.addUnexpectedSuccess(self)
                else:
                    result.addSuccess(self)
            if hasattr(result, "addDuration"):
                result.addDuration(self, _time.perf_counter() - start)
        finally:
            result.stopTest(self)
            self._result = None
            if own_result:
                result.stopTestRun()
        return result

    def debug(self):
        method = getattr(self, self._testMethodName)
        skip_reason = getattr(type(self), "__unittest_skip_why__", getattr(method, "__unittest_skip_why__", None))
        if skip_reason is not None:
            raise SkipTest(skip_reason)
        self.setUp()
        try:
            method()
        finally:
            try:
                self.tearDown()
            finally:
                self.doCleanups()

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
        if type(first) is type(second) and type(first) in self._type_equality_funcs:
            function = self._type_equality_funcs[type(first)]
            if isinstance(function, str):
                function = getattr(self, function)
            return function(first, second, msg=msg)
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

    def assertSequenceEqual(self, seq1, seq2, msg=None, seq_type=None):
        if seq_type is not None:
            self.assertIsInstance(seq1, seq_type)
            self.assertIsInstance(seq2, seq_type)
        self._check(len(seq1) == len(seq2) and all(a == b for a, b in zip(seq1, seq2)), msg, "sequences differ")

    def assertListEqual(self, list1, list2, msg=None):
        self.assertSequenceEqual(list1, list2, msg, list)

    def assertTupleEqual(self, tuple1, tuple2, msg=None):
        self.assertSequenceEqual(tuple1, tuple2, msg, tuple)

    def assertDictEqual(self, d1, d2, msg=None):
        self.assertIsInstance(d1, dict)
        self.assertIsInstance(d2, dict)
        self._check(d1 == d2, msg, "dictionaries differ")

    def assertSetEqual(self, set1, set2, msg=None):
        self._check(not (set1 - set2 or set2 - set1), msg, "sets differ")

    def assertMultiLineEqual(self, first, second, msg=None):
        self.assertIsInstance(first, str)
        self.assertIsInstance(second, str)
        self._check(first == second, msg, "strings differ")

    def assertDictContainsSubset(self, subset, dictionary, msg=None):
        self._check(all(key in dictionary and dictionary[key] == value for key, value in subset.items()), msg, "dictionary does not contain subset")

    def assertWarns(self, expected_warning, *args, **kwargs):
        context = _AssertWarnsContext(expected_warning, self)
        if not args:
            return context
        with context:
            args[0](*args[1:], **kwargs)

    def assertWarnsRegex(self, expected_warning, expected_regex, *args, **kwargs):
        context = _AssertWarnsContext(expected_warning, self, _re.compile(expected_regex))
        if not args:
            return context
        with context:
            args[0](*args[1:], **kwargs)

    def assertLogs(self, logger=None, level=None):
        return _AssertLogsContext(self, logger, level, False)

    def assertNoLogs(self, logger=None, level=None):
        return _AssertLogsContext(self, logger, level, True)


class FunctionTestCase(TestCase):
    def __init__(self, testFunc, setUp=None, tearDown=None, description=None):
        super().__init__("runTest")
        self._testFunc, self._setUpFunc, self._tearDownFunc = testFunc, setUp, tearDown
        self._description = description

    def setUp(self):
        if self._setUpFunc is not None:
            self._setUpFunc()

    def tearDown(self):
        if self._tearDownFunc is not None:
            self._tearDownFunc()

    def runTest(self):
        self._testFunc()

    def id(self):
        return self._testFunc.__name__

    def shortDescription(self):
        if self._description is not None:
            return self._description
        doc = getattr(self._testFunc, "__doc__", None)
        return doc.strip().splitlines()[0] if doc else None


class _ErrorHolder:
    def __init__(self, label):
        self.description = label

    def id(self):
        return self.description

    def __str__(self):
        return self.description

    def countTestCases(self):
        return 0


def _report_fixture(result, label, error):
    item = _ErrorHolder(label)
    if isinstance(error, SkipTest):
        result.addSkip(item, str(error))
    else:
        result.addError(item, (type(error), error, None))


def _flatten(suite):
    for item in suite:
        if isinstance(item, TestSuite):
            yield from _flatten(item)
        else:
            yield item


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

    def __len__(self):
        return len(self._tests)

    def __eq__(self, other):
        return isinstance(other, TestSuite) and self._tests == other._tests

    def countTestCases(self):
        return sum(test.countTestCases() for test in self._tests)

    def _finish_class(self, cls, result, failed):
        if cls is None or getattr(cls, "__unittest_skip__", False):
            return
        if not failed:
            try:
                cls.tearDownClass()
            except Exception as error:
                _report_fixture(result, "tearDownClass (" + cls.__name__ + ")", error)
        cls.doClassCleanups()
        for error in cls.tearDown_exceptions:
            _report_fixture(result, "tearDownClass (" + cls.__name__ + ")", error[1])

    def _finish_module(self, name, result, failed):
        if name is None:
            return
        module = _sys.modules.get(name)
        if module is not None and not failed and hasattr(module, "tearDownModule"):
            try:
                module.tearDownModule()
            except Exception as error:
                _report_fixture(result, "tearDownModule (" + name + ")", error)
        try:
            doModuleCleanups()
        except Exception as error:
            _report_fixture(result, "tearDownModule (" + name + ")", error)

    def run(self, result, debug=False):
        current_class, current_module = None, None
        class_failed, module_failed = False, False
        for test in _flatten(self):
            if result.shouldStop:
                break
            cls = type(test)
            module_name = getattr(cls, "__module__", "__main__")
            if cls is not current_class:
                if current_class is not None and not module_failed:
                    self._finish_class(current_class, result, class_failed)
                current_class = cls
                class_failed = False
                if module_name != current_module:
                    self._finish_module(current_module, result, module_failed)
                    current_module = module_name
                    module_failed = False
                    module = _sys.modules.get(current_module)
                    if module is not None and hasattr(module, "setUpModule"):
                        try:
                            module.setUpModule()
                        except Exception as error:
                            module_failed = True
                            _report_fixture(result, "setUpModule (" + current_module + ")", error)
                if not module_failed and not getattr(cls, "__unittest_skip__", False):
                    try:
                        cls.setUpClass()
                    except Exception as error:
                        class_failed = True
                        _report_fixture(result, "setUpClass (" + cls.__name__ + ")", error)
            if module_failed or class_failed:
                continue
            if debug:
                test.debug()
            else:
                test(result)
        if not module_failed:
            self._finish_class(current_class, result, class_failed)
        self._finish_module(current_module, result, module_failed)
        return result

    def __call__(self, result):
        return self.run(result)

    def debug(self):
        self.run(TestResult(), True)


BaseTestSuite = TestSuite


def _compare_names(a, b):
    return (a > b) - (a < b)


class _FailedTest(TestCase):
    def __init__(self, methodName, error):
        self._testMethodName = methodName
        self._cleanups = []
        self._result = None
        self._subtest = None
        self._error = error
        setattr(self, methodName, self.runTest)

    def runTest(self):
        raise self._error


class TestLoader:
    testMethodPrefix = "test"
    suiteClass = TestSuite
    testNamePatterns = None
    sortTestMethodsUsing = staticmethod(_compare_names)

    def __init__(self):
        self.errors = []

    def getTestCaseNames(self, testCaseClass):
        prefix = getattr(testCaseClass, "__module__", "__main__") + "." + getattr(testCaseClass, "__qualname__", testCaseClass.__name__) + "."
        names = [name for name, value in _getmembers(testCaseClass)
                 if name.startswith(self.testMethodPrefix) and callable(value)
                 and (self.testNamePatterns is None or any(_match_name(prefix + name, pattern) for pattern in self.testNamePatterns))]
        if self.sortTestMethodsUsing is not None:
            names.sort(key=_cmp_to_key(self.sortTestMethodsUsing))
        return names

    def loadTestsFromTestCase(self, testCaseClass):
        if issubclass(testCaseClass, TestSuite):
            raise TypeError("test case must not be a TestSuite")
        names = self.getTestCaseNames(testCaseClass)
        if not names and hasattr(testCaseClass, "runTest") and testCaseClass.runTest is not TestCase.runTest:
            names = ["runTest"]
        return self.suiteClass(testCaseClass(name) for name in names)

    def loadTestsFromModule(self, module, *, pattern=None):
        suites = []
        for name, obj in _getmembers(module):
            if isinstance(obj, type) and issubclass(obj, TestCase) and obj not in (TestCase, FunctionTestCase, _FailedTest):
                suites.append(self.loadTestsFromTestCase(obj))
        suite = self.suiteClass(suites)
        loader = getattr(module, "load_tests", None)
        if loader is None:
            return suite
        try:
            return loader(self, suite, pattern)
        except Exception as exc:
            return self._failed(module.__name__, exc)

    def _failed(self, name, exc):
        self.errors.append(type(exc).__name__ + ": " + str(exc))
        return self.suiteClass([_FailedTest(name, exc)])

    def loadTestsFromName(self, name, module=None):
        try:
            return self._load_name(name, module)
        except (ImportError, AttributeError) as exc:
            return self._failed(name.split(".")[-1], exc)

    def _load_name(self, name, module):
        parts = name.split(".")
        if module is None:
            for i in range(len(parts), 0, -1):
                candidate = ".".join(parts[:i])
                if candidate in _sys.modules:
                    module = _sys.modules[candidate]
                    parts = parts[i:]
                    break
        if module is None:
            raise ImportError("test module is not loaded in this project: " + name)
        obj, parent = module, None
        for part in parts:
            parent = obj
            obj = getattr(obj, part)
        if isinstance(obj, type) and issubclass(obj, TestCase):
            return self.loadTestsFromTestCase(obj)
        if isinstance(parent, type) and issubclass(parent, TestCase) and callable(obj):
            return self.suiteClass([parent(parts[-1])])
        if isinstance(obj, TestSuite):
            return obj
        if isinstance(obj, TestCase):
            return self.suiteClass([obj])
        if callable(obj):
            outcome = obj()
            if isinstance(outcome, TestSuite):
                return outcome
            if isinstance(outcome, TestCase):
                return self.suiteClass([outcome])
            raise TypeError("test factory did not return a test")
        return self.loadTestsFromModule(obj)

    def loadTestsFromNames(self, names, module=None):
        return self.suiteClass(self.loadTestsFromName(name, module) for name in names)

    def discover(self, start_dir, pattern="test*.py", top_level_dir=None):
        raise NotImplementedError("Scratch cannot import new Python source from the filesystem at runtime; use explicit bundled test modules")


defaultTestLoader = TestLoader()


def getTestCaseNames(testCaseClass, prefix="test", sortUsing=None, testNamePatterns=None):
    loader = TestLoader()
    loader.testMethodPrefix = prefix
    loader.sortTestMethodsUsing = sortUsing if sortUsing is not None else _compare_names
    loader.testNamePatterns = testNamePatterns
    return loader.getTestCaseNames(testCaseClass)


def makeSuite(testCaseClass, prefix="test", sortUsing=None, suiteClass=TestSuite):
    loader = TestLoader()
    loader.testMethodPrefix, loader.suiteClass = prefix, suiteClass
    if sortUsing is not None:
        loader.sortTestMethodsUsing = sortUsing
    return loader.loadTestsFromTestCase(testCaseClass)


def findTestCases(module, prefix="test", sortUsing=None, suiteClass=TestSuite):
    loader = TestLoader()
    loader.testMethodPrefix, loader.suiteClass = prefix, suiteClass
    if sortUsing is not None:
        loader.sortTestMethodsUsing = sortUsing
    return loader.loadTestsFromModule(module)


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


class TextTestResult(TestResult):
    separator1 = "=" * 70
    separator2 = "-" * 70

    def __init__(self, stream, descriptions, verbosity, *, durations=None):
        super().__init__(stream, descriptions, verbosity)
        self.stream, self.descriptions = stream, descriptions
        self.showAll = verbosity > 1
        self.dots = verbosity == 1
        self.durations = durations

    def getDescription(self, test):
        doc = test.shortDescription() if hasattr(test, "shortDescription") else None
        return str(test) + "\n" + doc if self.descriptions and doc else str(test)

    def startTest(self, test):
        super().startTest(test)
        if self.showAll:
            self.stream.write(self.getDescription(test) + " ... ")

    def _status(self, name, dot):
        if self.showAll:
            self.stream.write(name + "\n")
        elif self.dots:
            self.stream.write(dot)

    def addSuccess(self, test):
        super().addSuccess(test)
        self._status("ok", ".")

    def addError(self, test, err):
        super().addError(test, err)
        self._status("ERROR", "E")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._status("FAIL", "F")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._status("skipped " + repr(reason), "s")

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._status("expected failure", "x")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._status("unexpected success", "u")

    def printErrorList(self, flavour, errors):
        for test, err in errors:
            self.stream.write(self.separator1 + "\n" + flavour + ": " + self.getDescription(test) + "\n")
            self.stream.write(self.separator2 + "\n" + err + "\n")

    def printErrors(self):
        if self.dots or self.showAll:
            self.stream.write("\n")
        self.printErrorList("ERROR", self.errors)
        self.printErrorList("FAIL", self.failures)


class TextTestRunner:
    resultclass = TextTestResult

    def __init__(self, stream=None, descriptions=True, verbosity=1, failfast=False, buffer=False, resultclass=None,
                 warnings=None, *, tb_locals=False, durations=None):
        self.stream = _sys.stderr if stream is None else stream
        self.verbosity, self.descriptions = verbosity, descriptions
        self.failfast, self.buffer, self.tb_locals = failfast, buffer, tb_locals
        self.warnings, self.durations = warnings, durations
        if resultclass is not None:
            self.resultclass = resultclass

    def _makeResult(self):
        return self.resultclass(self.stream, self.descriptions, self.verbosity)

    def run(self, test):
        result = self._makeResult()
        registerResult(result)
        result.failfast, result.buffer, result.tb_locals = self.failfast, self.buffer, self.tb_locals
        result.startTestRun()
        start = _time.perf_counter()
        try:
            test(result)
        finally:
            result.stopTestRun()
        if hasattr(result, "printErrors"):
            result.printErrors()
        elapsed = _time.perf_counter() - start
        self.stream.write("-" * 70 + "\n")
        self.stream.write("Ran " + str(result.testsRun) + (" test" if result.testsRun == 1 else " tests") + " in %.3fs\n\n" % elapsed)
        summaries = []
        for name, values in [("failures", result.failures), ("errors", result.errors), ("skipped", result.skipped), ("expected failures", result.expectedFailures), ("unexpected successes", result.unexpectedSuccesses)]:
            if values:
                summaries.append(name + "=" + str(len(values)))
        self.stream.write(("OK" if result.wasSuccessful() else "FAILED") + (" (" + ", ".join(summaries) + ")" if summaries else "") + "\n")
        return result


_registered_results = []


def registerResult(result):
    if result not in _registered_results:
        _registered_results.append(result)


def removeResult(result):
    if result in _registered_results:
        _registered_results.remove(result)
        return True
    return False


def installHandler():
    raise NotImplementedError("Scratch does not expose host interrupt signals")


def removeHandler(method=None):
    if method is not None:
        return method


class TestProgram:
    def __init__(self, module="__main__", defaultTest=None, argv=None, testRunner=None, testLoader=defaultTestLoader,
                 exit=True, verbosity=1, failfast=None, catchbreak=None, buffer=None, warnings=None,
                 *, tb_locals=False, durations=None):
        self.module = _sys.modules[module] if isinstance(module, str) else module
        args = list(_sys.argv if argv is None else argv)
        self.progName = args[0] if args else "unittest"
        names = []
        i = 1
        while i < len(args):
            word = args[i]
            if word in ("-v", "--verbose"):
                verbosity = 2
            elif word in ("-q", "--quiet"):
                verbosity = 0
            elif word in ("-f", "--failfast"):
                failfast = True
            elif word in ("-b", "--buffer"):
                buffer = True
            elif word in ("-c", "--catch"):
                catchbreak = True
            elif word == "-k":
                i += 1
                pattern = args[i]
                if "*" not in pattern:
                    pattern = "*" + pattern + "*"
                if testLoader.testNamePatterns is None:
                    testLoader.testNamePatterns = []
                testLoader.testNamePatterns.append(pattern)
            elif word.startswith("-"):
                raise ValueError("unsupported unittest option: " + word)
            else:
                names.append(word)
            i += 1
        if not names and defaultTest is not None:
            names = [defaultTest] if isinstance(defaultTest, str) else list(defaultTest)
        if catchbreak:
            installHandler()
        self.test = testLoader.loadTestsFromNames(names, self.module) if names else testLoader.loadTestsFromModule(self.module)
        if testRunner is None:
            testRunner = TextTestRunner
        if isinstance(testRunner, type):
            testRunner = testRunner(verbosity=verbosity, failfast=failfast, buffer=buffer, warnings=warnings, tb_locals=tb_locals, durations=durations)
        self.result = testRunner.run(self.test)
        if exit:
            _sys.exit(not self.result.wasSuccessful())


main = TestProgram
