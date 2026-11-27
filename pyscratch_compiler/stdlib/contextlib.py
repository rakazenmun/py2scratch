class AbstractContextManager:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        raise NotImplementedError

    @classmethod
    def __class_getitem__(cls, item):
        return _GenericAlias(cls, item)


class ContextDecorator:
    def _recreate_cm(self):
        return self

    def __call__(self, function):
        def wrapped(*args, **kwargs):
            with self._recreate_cm():
                return function(*args, **kwargs)
        return wrapped


class nullcontext(AbstractContextManager):
    def __init__(self, enter_result=None):
        self.enter_result = enter_result

    def __enter__(self):
        return self.enter_result

    def __exit__(self, exc_type, exc, traceback):
        pass


class closing(AbstractContextManager):
    def __init__(self, thing):
        self.thing = thing

    def __enter__(self):
        return self.thing

    def __exit__(self, exc_type, exc, traceback):
        self.thing.close()


class suppress(AbstractContextManager):
    def __init__(self, *exceptions):
        self._exceptions = exceptions

    def __enter__(self):
        return None

    def __exit__(self, exc_type, exc, traceback):
        return exc is not None and isinstance(exc, self._exceptions)


class _GeneratorManager(AbstractContextManager, ContextDecorator):
    def __init__(self, function, args, kwargs):
        self._function, self._args, self._kwargs = function, args, kwargs
        self.gen = function(*args, **kwargs)

    def _recreate_cm(self):
        return _GeneratorManager(self._function, self._args, self._kwargs)

    def __enter__(self):
        try:
            return next(self.gen)
        except StopIteration:
            raise RuntimeError("generator didn't yield")

    def __exit__(self, exc_type, exc, traceback):
        if exc_type is None:
            try:
                next(self.gen)
            except StopIteration:
                return False
            self.gen.close()
            raise RuntimeError("generator didn't stop")
        try:
            self.gen.throw(exc)
        except StopIteration as stop:
            return stop is not exc
        except BaseException as error:
            if error is exc:
                return False
            raise
        self.gen.close()
        raise RuntimeError("generator didn't stop after throw")


def contextmanager(function):
    def manager(*args, **kwargs):
        return _GeneratorManager(function, args, kwargs)
    return manager


class ExitStack(AbstractContextManager):
    def __init__(self):
        self._callbacks = []

    def __enter__(self):
        return self

    def push(self, exit):
        callback = getattr(exit, "__exit__", None)
        self._callbacks.append(exit if callback is None else callback)
        return exit

    def callback(self, callback, /, *args, **kwargs):
        def wrapped(exc_type, exc, traceback):
            callback(*args, **kwargs)
        self._callbacks.append(wrapped)
        return callback

    def enter_context(self, manager):
        enter = getattr(manager, "__enter__", None)
        leave = getattr(manager, "__exit__", None)
        if enter is None or leave is None:
            raise TypeError("object does not support the context manager protocol")
        value = enter()
        self._callbacks.append(leave)
        return value

    def pop_all(self):
        stack = type(self)()
        stack._callbacks, self._callbacks = self._callbacks, []
        return stack

    def close(self):
        self.__exit__(None, None, None)

    def __exit__(self, exc_type, exc, traceback):
        received = exc_type is not None
        suppressed = False
        pending = False
        while self._callbacks:
            callback = self._callbacks.pop()
            try:
                if callback(exc_type, exc, traceback):
                    exc_type, exc, traceback = None, None, None
                    suppressed, pending = True, False
            except BaseException as error:
                exc_type, exc, traceback = type(error), error, None
                pending = True
        if pending:
            raise exc
        return received and suppressed


class _RedirectStream(AbstractContextManager):
    def __init__(self, new_target):
        self._new_target = new_target
        self._old_targets = []

    def __enter__(self):
        import sys
        self._old_targets.append(getattr(sys, self._stream))
        setattr(sys, self._stream, self._new_target)
        return self._new_target

    def __exit__(self, *details):
        import sys
        setattr(sys, self._stream, self._old_targets.pop())


class redirect_stdout(_RedirectStream):
    _stream = "stdout"


class redirect_stderr(_RedirectStream):
    _stream = "stderr"


class chdir(AbstractContextManager):
    def __init__(self, path):
        self.path = path
        self._old_cwd = []

    def __enter__(self):
        from _vfs import getcwd, chdir
        self._old_cwd.append(getcwd())
        chdir(self.path)

    def __exit__(self, *details):
        from _vfs import chdir
        chdir(self._old_cwd.pop())

