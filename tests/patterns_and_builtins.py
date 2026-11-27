class Point:
    __match_args__ = ("x", "y")
    def __init__(self, x, y):
        self.x = x
        self.y = y

def describe(item):
    match item:
        case Point(x, y=0) if x > 0:
            return ("axis", x)
        case {"rank": 1 | 2, "data": [head, *remaining], **rest}:
            return (head, remaining, rest)
        case [start, *middle, end]:
            return (start, middle, end)
        case True:
            return "yes"
        case int(x):
            return x * 10
        case None:
            return "empty"
        case _:
            return "other"

print(describe(Point(5, 0)))
print(describe({"data": [1, 2, 3], "rank": 2, "name": "item"}))
print(describe(range(5)))
print(describe(True), describe(2), describe(None), describe("not sequence"))
data = [1]
alias = data
data += (2, 3)
data[1] += 10
alias *= 2
print(data, data is alias)
data += (x * x for x in range(3))
print(data)
print(list(enumerate(map(lambda x: x * 2, range(4)), 1)))
print(list(zip("AB", range(3))))
print(list(filter(None, [0, "", 7, None])), sum(range(7)), any([0, "x"]), all([1, "x"]))
