import sys
from heapq import heappop, heappush


def solve():
    values = iter(map(int, sys.stdin.buffer.read().split()))
    n, m, start = next(values), next(values), next(values)
    graph = [[] for _ in range(n)]
    for _ in range(m):
        u, v, weight = next(values), next(values), next(values)
        graph[u].append((v, weight))

    distances = [None] * n
    distances[start] = 0
    queue = [(0, start)]
    while queue:
        distance, node = heappop(queue)
        if distance != distances[node]:
            continue
        for neighbor, weight in graph[node]:
            candidate = distance + weight
            current = distances[neighbor]
            if current is None or candidate < current:
                distances[neighbor] = candidate
                heappush(queue, (candidate, neighbor))

    print(*(distance if distance is not None else -1 for distance in distances))


if __name__ == "__main__":
    solve()
