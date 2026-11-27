def _rise(heap, start, position):
    item = heap[position]
    while position > start:
        parent = (position - 1) // 2
        if item < heap[parent]:
            heap[position] = heap[parent]
            position = parent
        else:
            break
    heap[position] = item


def _sink(heap, position):
    size = len(heap)
    start = position
    item = heap[position]
    child = 2 * position + 1
    while child < size:
        right = child + 1
        if right < size and not heap[child] < heap[right]:
            child = right
        heap[position] = heap[child]
        position = child
        child = 2 * position + 1
    heap[position] = item
    _rise(heap, start, position)


def heappush(heap, item, /):
    heap.append(item)
    _rise(heap, 0, len(heap) - 1)


def heappop(heap, /):
    last = heap.pop()
    if heap:
        first = heap[0]
        heap[0] = last
        _sink(heap, 0)
        return first
    return last


def heapify(x, /):
    for index in range(len(x) // 2 - 1, -1, -1):
        _sink(x, index)


def heapreplace(heap, item, /):
    first = heap[0]
    heap[0] = item
    _sink(heap, 0)
    return first


def heappushpop(heap, item, /):
    if heap and heap[0] < item:
        return heapreplace(heap, item)
    return item


def nlargest(n, iterable, key=None):
    if n <= 0:
        return []
    return sorted(iterable, key=key, reverse=True)[:n]


def nsmallest(n, iterable, key=None):
    if n <= 0:
        return []
    return sorted(iterable, key=key)[:n]


def merge(*iterables, key=None, reverse=False):
    iterators = [iter(iterable) for iterable in iterables]
    missing = object()
    heads = [next(iterator, missing) for iterator in iterators]
    keys = [value if key is None or value is missing else key(value) for value in heads]
    while True:
        best = -1
        for i, value in enumerate(heads):
            if value is not missing:
                if best == -1 or ((keys[best] < keys[i]) if reverse else (keys[i] < keys[best])):
                    best = i
        if best == -1:
            return
        yield heads[best]
        value = next(iterators[best], missing)
        heads[best] = value
        keys[best] = value if key is None or value is missing else key(value)
