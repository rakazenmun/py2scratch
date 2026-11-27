class CycleError(ValueError):
    pass


class TopologicalSorter:
    def __init__(self, graph=None):
        self._successors = {}
        self._counts = {}
        self._ready = None
        self._given = set()
        self._completed = set()
        if graph is not None:
            for node, parents in graph.items():
                self.add(node, *parents)

    def add(self, node, *predecessors):
        if self._ready is not None:
            raise ValueError("nodes cannot be added after prepare")
        self._successors.setdefault(node, [])
        self._counts[node] = self._counts.get(node, 0) + len(predecessors)
        for predecessor in predecessors:
            self._counts.setdefault(predecessor, 0)
            self._successors.setdefault(predecessor, []).append(node)

    def _cycle(self):
        visited = set()
        for origin in self._counts:
            if origin in visited:
                continue
            path = [origin]
            positions = {origin: 0}
            stack = [iter(self._successors[origin])]
            visited.add(origin)
            while stack:
                try:
                    child = next(stack[-1])
                except StopIteration:
                    stack.pop()
                    del positions[path.pop()]
                    continue
                if child in positions:
                    return path[positions[child]:] + [child]
                if child not in visited:
                    positions[child] = len(path)
                    path.append(child)
                    stack.append(iter(self._successors[child]))
                    visited.add(child)
        return None

    def prepare(self):
        if self._ready is not None:
            raise ValueError("cannot prepare more than once")
        self._ready = [node for node in self._counts if not self._counts[node]]
        cycle = self._cycle()
        if cycle is not None:
            raise CycleError("nodes are in a cycle", cycle)

    def get_ready(self):
        if self._ready is None:
            raise ValueError("prepare must be called first")
        ready = tuple(self._ready)
        self._given.update(ready)
        self._ready.clear()
        return ready

    def is_active(self):
        if self._ready is None:
            raise ValueError("prepare must be called first")
        return bool(self._ready) or len(self._given) > len(self._completed)

    def __bool__(self):
        return self.is_active()

    def done(self, *nodes):
        if self._ready is None:
            raise ValueError("prepare must be called first")
        for node in nodes:
            if node not in self._given or node in self._completed:
                raise ValueError("node was not ready or was already marked done")
            self._completed.add(node)
            for child in self._successors[node]:
                self._counts[child] -= 1
                if not self._counts[child]:
                    self._ready.append(child)

    def static_order(self):
        self.prepare()
        while self.is_active():
            ready = self.get_ready()
            yield from ready
            self.done(*ready)
