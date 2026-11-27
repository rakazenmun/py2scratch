from colorsys import rgb_to_hsv, hsv_to_rgb, rgb_to_hls, hls_to_rgb, rgb_to_yiq, yiq_to_rgb
from keyword import iskeyword, issoftkeyword
from math import isclose
from queue import Empty, Full, LifoQueue, PriorityQueue, Queue, SimpleQueue

rgb = (0.2, 0.55, 0.97)
for convert, restore in ((rgb_to_hsv, hsv_to_rgb), (rgb_to_hls, hls_to_rgb), (rgb_to_yiq, yiq_to_rgb)):
    assert all(isclose(a, b) for a, b in zip(rgb, restore(*convert(*rgb))))
print(rgb_to_hsv(1.0, 0.0, 0.0), rgb_to_hls(0.5, 0.5, 0.5))
print(iskeyword("def"), iskeyword("DEF"), issoftkeyword("match"), iskeyword("match"))

queue = Queue(2)
queue.put(1)
queue.put_nowait(2)
assert queue.full()
try:
    queue.put_nowait(3)
except Full:
    print("full")
print(queue.get_nowait(), queue.get())
queue.task_done()
queue.task_done()
queue.join()
try:
    queue.get_nowait()
except Empty:
    print("empty")
lifo = LifoQueue()
for value in (1, 2, 3):
    lifo.put_nowait(value)
print([lifo.get() for _ in range(3)])
priority = PriorityQueue()
for value in ((2, "b"), (1, "a"), (2, "a")):
    priority.put(value)
print([priority.get() for _ in range(3)])
simple = SimpleQueue()
simple.put("tail")
assert simple.qsize() == 1
print(simple.get_nowait(), simple.empty())
