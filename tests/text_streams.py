import sys

print(sys.getrecursionlimit())
sys.setrecursionlimit(4000)
assert sys.getrecursionlimit() == 4000
print(sys.stdin.readline(2), end="|")
print(input("prompt "))
print(sys.stdin.read(2))
print(list(sys.stdin))
assert sys.stdin.readline() == ""
try:
    input()
except EOFError:
    print("eof")
assert sys.stdout.write("foo") == 3
sys.stdout.writelines(["bar", "\n"])
sys.stdout.flush()
