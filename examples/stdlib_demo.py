import json
import random
from fractions import Fraction
from io import StringIO


rng = random.Random(7)
picks = rng.sample(range(1, 11), 3)
average = Fraction(sum(picks), len(picks))
with StringIO() as stream:
    json.dump({"average": str(average), "picks": picks}, stream, sort_keys=True)
    stream.seek(0)
    print(stream.read())
