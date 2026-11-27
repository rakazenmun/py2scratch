from time import perf_counter as default_timer

default_number = 1000000
default_repeat = 5


def _pass():
    pass


def _as_callable(value):
    if callable(value):
        return value
    if value == "pass" or value == "":
        return _pass
    if isinstance(value, str):
        raise NotImplementedError("timeit supports callable statements and setup functions")
    raise ValueError("statement or setup must be callable")


class Timer:
    def __init__(self, stmt="pass", setup="pass", timer=default_timer, globals=None):
        self._statement = _as_callable(stmt)
        self._setup = _as_callable(setup)
        self.timer = timer

    def timeit(self, number=default_number):
        self._setup()
        start = self.timer()
        for _ in range(number):
            self._statement()
        return self.timer() - start

    def repeat(self, repeat=default_repeat, number=default_number):
        return [self.timeit(number) for _ in range(repeat)]

    def autorange(self, callback=None):
        multiplier = 1
        while True:
            for factor in (1, 2, 5):
                number = factor * multiplier
                elapsed = self.timeit(number)
                if callback is not None:
                    callback(number, elapsed)
                if elapsed >= 0.2:
                    return number, elapsed
            multiplier *= 10


def timeit(stmt="pass", setup="pass", timer=default_timer, number=default_number, globals=None):
    return Timer(stmt, setup, timer, globals).timeit(number)


def repeat(stmt="pass", setup="pass", timer=default_timer, repeat=default_repeat, number=default_number, globals=None):
    return Timer(stmt, setup, timer, globals).repeat(repeat, number)
