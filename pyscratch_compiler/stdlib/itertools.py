_missing = object()


def accumulate(iterable, func=None, *, initial=None):
    iterator = iter(iterable)
    value = next(iterator, _missing) if initial is None else initial
    if value is _missing:
        return
    yield value
    for item in iterator:
        value = value + item if func is None else func(value, item)
        yield value


def _chain_from_iterable(iterable, /):
    for group in iterable:
        yield from group


def chain(*iterables):
    return _chain_from_iterable(iterables)


chain.from_iterable = _chain_from_iterable


def count(start=0, step=1):
    while True:
        yield start
        start += step


def repeat(value, times=_missing, /):
    if times is _missing:
        while True:
            yield value
    if not isinstance(times, int):
        raise TypeError("times must be an integer")
    for _ in range(times):
        yield value


def cycle(iterable, /):
    saved = []
    for item in iterable:
        saved.append(item)
        yield item
    while saved:
        yield from saved


def pairwise(iterable, /):
    iterator = iter(iterable)
    previous = next(iterator, _missing)
    if previous is not _missing:
        for current in iterator:
            yield previous, current
            previous = current


def islice(iterable, /, *bounds):
    size = len(bounds)
    if size < 1 or size > 3:
        raise TypeError("islice expects stop or start, stop, step")
    if size == 1:
        start, stop, step = 0, bounds[0], 1
    else:
        start, stop = bounds[0:2]
        step = bounds[2] if size == 3 else 1
    start = 0 if start is None else start
    step = 1 if step is None else step
    if not isinstance(start, int) or start < 0 or (stop is not None and (not isinstance(stop, int) or stop < 0)):
        raise ValueError("islice bounds must be nonnegative integers or None")
    if not isinstance(step, int) or step <= 0:
        raise ValueError("islice step must be a positive integer")
    iterator = iter(iterable)
    for _ in range(start):
        if next(iterator, _missing) is _missing:
            return
    position = start
    target = start
    while stop is None or position < stop:
        item = next(iterator, _missing)
        if item is _missing:
            return
        if position == target:
            yield item
            target += step
        position += 1


def compress(data, selectors, /):
    for value, selector in zip(data, selectors):
        if selector:
            yield value


def starmap(function, iterable, /):
    for args in iterable:
        yield function(*args)


def filterfalse(function, iterable, /):
    for value in iterable:
        if not (value if function is None else function(value)):
            yield value


def takewhile(predicate, iterable, /):
    for item in iterable:
        if not predicate(item):
            return
        yield item


def dropwhile(predicate, iterable, /):
    iterator = iter(iterable)
    for item in iterator:
        if not predicate(item):
            yield item
            yield from iterator
            return


def zip_longest(*iterables, fillvalue=None):
    iterators = [iter(iterable) for iterable in iterables]
    active = len(iterators)
    while active:
        row = []
        for index, iterator in enumerate(iterators):
            if iterator is None:
                row.append(fillvalue)
            else:
                item = next(iterator, _missing)
                if item is _missing:
                    active -= 1
                    if not active:
                        return
                    iterators[index] = None
                    item = fillvalue
                row.append(item)
        yield tuple(row)


def groupby(iterable, key=None):
    iterator = iter(iterable)
    current = next(iterator, _missing)
    current_key = current if key is None or current is _missing else key(current)
    active = 0

    def advance():
        nonlocal current, current_key
        current = next(iterator, _missing)
        current_key = current if key is None or current is _missing else key(current)

    def group(target, token):
        while active == token and current is not _missing and current_key == target:
            yield current
            if active == token:
                advance()

    while current is not _missing:
        target = current_key
        yield target, group(target, active)
        active += 1
        while current is not _missing and current_key == target:
            advance()


def product(*iterables, repeat=1):
    if not isinstance(repeat, int):
        raise TypeError("repeat must be an integer")
    if repeat < 0:
        raise ValueError("repeat must be nonnegative")
    if repeat == 0:
        yield ()
        return
    pools = [tuple(iterable) for iterable in iterables] * repeat
    if not all(pools):
        return
    positions = [0] * len(pools)
    while True:
        yield tuple(pool[position] for pool, position in zip(pools, positions))
        index = len(pools) - 1
        while index >= 0:
            positions[index] += 1
            if positions[index] < len(pools[index]):
                break
            positions[index] = 0
            index -= 1
        if index < 0:
            return


def permutations(iterable, r=None):
    pool = tuple(iterable)
    size = len(pool)
    if r is None:
        r = size
    if not isinstance(r, int):
        raise TypeError("r must be an integer")
    if r < 0:
        raise ValueError("r must be nonnegative")
    if r > size:
        return
    indices = list(range(size))
    cycles = list(range(size, size - r, -1))
    yield tuple(pool[index] for index in indices[:r])
    while True:
        for i in range(r - 1, -1, -1):
            cycles[i] -= 1
            if cycles[i] == 0:
                shifted = indices.pop(i)
                indices.append(shifted)
                cycles[i] = size - i
            else:
                j = -cycles[i]
                indices[i], indices[j] = indices[j], indices[i]
                yield tuple(pool[index] for index in indices[:r])
                break
        else:
            return


def combinations(iterable, r, /):
    pool = tuple(iterable)
    size = len(pool)
    if not isinstance(r, int):
        raise TypeError("r must be an integer")
    if r < 0:
        raise ValueError("r must be nonnegative")
    if r > size:
        return
    indices = list(range(r))
    while True:
        yield tuple(pool[index] for index in indices)
        for i in range(r - 1, -1, -1):
            if indices[i] < size - r + i:
                indices[i] += 1
                for j in range(i + 1, r):
                    indices[j] = indices[j - 1] + 1
                break
        else:
            return


def combinations_with_replacement(iterable, r, /):
    pool = tuple(iterable)
    if not isinstance(r, int):
        raise TypeError("r must be an integer")
    if r < 0:
        raise ValueError("r must be nonnegative")
    if not pool and r:
        return
    indices = [0] * r
    while True:
        yield tuple(pool[index] for index in indices)
        for i in range(r - 1, -1, -1):
            if indices[i] < len(pool) - 1:
                value = indices[i] + 1
                for j in range(i, r):
                    indices[j] = value
                break
        else:
            return


def batched(iterable, n, /):
    if not isinstance(n, int):
        raise TypeError("batch size must be an integer")
    if n < 1:
        raise ValueError("n must be at least one")
    return _batches(iter(iterable), n)


def _batches(iterator, n):
    while True:
        batch = tuple(islice(iterator, n))
        if not batch:
            return
        yield batch


class _TeeState:
    def __init__(self, iterator, n):
        self.iterator = iterator
        from collections import deque
        self.buffers = [deque() for _ in range(n)]

    def copy(self, index):
        buffer = self.buffers[index]
        while True:
            if not buffer:
                value = next(self.iterator, _missing)
                if value is _missing:
                    return
                for other in self.buffers:
                    other.append(value)
            yield buffer.popleft()


def tee(iterable, n=2, /):
    if not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must be nonnegative")
    state = _TeeState(iter(iterable), n)
    return tuple(state.copy(index) for index in range(n))
