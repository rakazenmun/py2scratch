"""Run one example for each bundled module on Python 3.12+ or in Scratch."""

import argparse
import cmath
import copyreg
import dataclasses
import gzip
import inspect
import ipaddress
import logging
import reprlib
import stat
import stringprep
import time
import timeit
import token
import tokenize
import typing
import unicodedata
import unittest
import uuid
import warnings
import zlib
from array import array
import base64
import binascii
import bisect
import calendar
import codecs
import collections
import colorsys
import configparser
import contextlib
import copy
import csv
import datetime
import decimal
import difflib
import fnmatch
import fractions
import functools
import getopt
import graphlib
import heapq
import html
import io
import itertools
import json
import keyword
import math
import ntpath
import operator
from pathlib import PurePosixPath
import posixpath
import pprint
import queue
import quopri
import random
import re
import shlex
import statistics
import string
import struct
import sys
import textwrap
import types


def show(module, result):
    print(module + " | " + str(result))


def main():
    print("PYTHON TO SCRATCH")
    print("64 standard-library demos")

    parser = argparse.ArgumentParser(prog="demo", add_help=False)
    parser.add_argument("--rounds", type=int)
    show("argparse", parser.parse_args(["--rounds", "3"]).rounds)

    values = array("h", [3, -2, 7])
    values.reverse()
    show("array", values.tolist())
    show("base64", base64.b64encode(b"Scratch"))
    show("binascii", binascii.hexlify(b"Scratch"))
    show("bisect", "Insert 4 at " + str(bisect.bisect_left([2, 4, 4, 9], 4)))
    show("calendar", "February 2028 has " + str(calendar.monthrange(2028, 2)[1]) + " days")
    show("cmath", cmath.sqrt(-9))
    show("codecs", codecs.decode("uryyb", "rot_13"))
    show("collections", collections.Counter("banana").most_common(2))
    show("colorsys", "Red in HSV " + str(colorsys.rgb_to_hsv(1.0, 0.0, 0.0)))

    settings = configparser.ConfigParser()
    settings.read_string("[project]\nname = Python to Scratch\nblocks = 64\n")
    show("configparser", (settings["project"]["name"], settings.getint("project", "blocks")))
    with contextlib.ExitStack() as stack:
        stream = stack.enter_context(io.StringIO("Clean up automatically"))
        text = stream.read()
    show("contextlib", (text, stream.closed))
    original = [[1, 2]]
    clone = copy.deepcopy(original)
    clone[0].append(3)
    show("copy", (original, clone))

    class Record:
        def __init__(self, value):
            self.value = value
    copyreg.pickle(Record, lambda item: (Record, (item.value,)))
    show("copyreg", copy.copy(Record("registered")).value)

    stream = io.StringIO()
    csv.writer(stream).writerow(["Scratch, MIT", 64])
    stream.seek(0)
    show("csv", next(csv.reader(stream)))
    @dataclasses.dataclass(order=True)
    class Edge:
        cost: int
        target: int
    show("dataclasses", sorted([Edge(5, 2), Edge(1, 3)]))

    tomorrow = datetime.date(2028, 2, 28) + datetime.timedelta(days=1)
    show("datetime", tomorrow.isoformat())
    show("decimal", decimal.Decimal("0.1") + decimal.Decimal("0.2"))
    show("difflib", difflib.get_close_matches("scrath", ["scratch", "sprite", "stage"], n=1))
    show("fnmatch", fnmatch.filter(["main.py", "notes.txt", "stage.py"], "*.py"))
    show("fractions", fractions.Fraction(1, 3) + fractions.Fraction(1, 6))
    show("functools", functools.reduce(operator.mul, [2, 3, 4], 1))
    show("getopt", getopt.getopt(["-n", "3", "demo.py"], "n:"))
    graph = {"run": ("compile",), "compile": ("write",)}
    show("graphlib", list(graphlib.TopologicalSorter(graph).static_order()))

    show("gzip", gzip.decompress(gzip.compress(b"OK", compresslevel=0, mtime=0)))

    heap = [8, 3, 11]
    heapq.heapify(heap)
    heapq.heappush(heap, 1)
    show("heapq", heapq.heappop(heap))
    show("html", html.unescape("&lt;code&gt; &amp; blocks"))
    def annotated(a: int, b=2) -> int:
        return a + b
    show("inspect", str(inspect.signature(annotated)))
    with io.StringIO("blocks\npython") as stream:
        show("io", stream.readline().strip())
    network = ipaddress.ip_network("10.0.0.0/30")
    show("ipaddress", (ipaddress.ip_address("10.0.0.2") in network, str(network.broadcast_address)))
    show("itertools", list(itertools.accumulate([2, 3, 5, 7])))
    show("json", json.dumps({"blocks": [1, 2], "ready": True}, sort_keys=True))
    show("keyword", "while is a keyword: " + str(keyword.iskeyword("while")))
    log_stream = io.StringIO()
    handler = logging.StreamHandler(log_stream)
    logger = logging.getLogger("demo")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.info("compiled %d blocks", 64)
    show("logging", log_stream.getvalue().strip())
    show("math", (math.gcd(84, 126), math.comb(10, 3)))
    show("ntpath", ntpath.normpath("C:/Projects/old/../Scratch"))
    show("operator", operator.itemgetter(1, 0)(("left", "right")))
    path = PurePosixPath("/projects") / "demo.py"
    show("pathlib", path.with_suffix(".sb3").as_posix())
    show("posixpath", posixpath.normpath("/projects/old/../demo.py"))
    show("pprint", pprint.pformat({"z": 1, "a": [2, 3]}))

    work = queue.Queue()
    work.put("first")
    work.put("second")
    show("queue", (work.get_nowait(), work.get_nowait()))
    show("quopri", quopri.encodestring(b"Caf\xc3\xa9"))
    show("random", random.Random(7).sample(range(1, 11), 3))
    show("re", re.findall(r"\d+", "stage 12, sprite 7"))
    show("reprlib", reprlib.Repr(maxlist=3).repr(list(range(10))))
    show("shlex", shlex.split('run "one test" --fast'))
    show("stat", stat.filemode(stat.S_IFDIR | 0o755))
    show("statistics", statistics.median([2, 10, 12, 20]))
    show("string", (string.ascii_uppercase[:5], string.digits))
    show("stringprep", stringprep.map_table_b2("ß"))
    show("struct", struct.pack(">HI", 513, 1024).hex())
    show("sys", sys.maxsize)
    show("textwrap", textwrap.wrap("Python code becomes Scratch blocks", width=15))
    show("time", time.strftime("%Y-%m-%d", time.gmtime(0)))
    show("timeit", timeit.timeit(lambda: 2 + 3, number=2) >= 0)
    show("token", token.tok_name[token.NAME])
    tokens = tokenize.generate_tokens(io.StringIO("x=2\n").readline)
    show("tokenize", [(token.tok_name[item.type], item.string) for item in tokens if item.type in (token.NAME, token.OP, token.NUMBER)])
    show("types", types.SimpleNamespace(stage="ready", sprites=2))

    show("typing", typing.get_origin(typing.List[int]) is list)
    show("unicodedata", unicodedata.normalize("NFC", "é"))
    class Checks(unittest.TestCase):
        def runTest(self):
            self.assertEqual(2 + 3, 5)
    show("unittest", Checks().run().wasSuccessful())
    show("uuid", uuid.UUID("12345678-1234-4678-9234-567812345678").version)
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        warnings.warn("Compiler ready")
    show("warnings", str(captured[0].message))
    show("zlib", zlib.adler32(b"Scratch"))
    print("All 64 demos finished")


if __name__ == "__main__":
    main()
    sys.exit(0)
