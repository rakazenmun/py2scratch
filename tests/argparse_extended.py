import argparse
from pathlib import Path

class Upper(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        setattr(namespace, self.dest, values.upper())

p = argparse.ArgumentParser(prog="tool", description="A portable tool.", formatter_class=argparse.ArgumentDefaultsHelpFormatter, exit_on_error=False)
p.add_argument("--cache", action=argparse.BooleanOptionalAction, default=True, help="cache results")
p.add_argument("--count", type=int, default=2, help="item count")
g = p.add_argument_group("custom", "Custom arguments.")
g.add_argument("--name", action=Upper, help="a name")
sub = p.add_subparsers(dest="command", required=True, title="commands")
run = sub.add_parser("run", aliases=["r"], help="run a task")
run.add_argument("target")
run.add_argument("-n", type=int, default=1)
print(p.parse_args(["--no-cache", "--name", "hello", "r", "main", "-n", "3"]))
print(p.format_usage().strip())
text = p.format_help()
print("A portable tool." in text, "(default: 2)" in text, "commands:" in text, "run (r)" in text)
print(run.format_help().splitlines()[0])
p2=argparse.ArgumentParser(prog="mix", add_help=False, conflict_handler="resolve")
p2.add_argument("-x","--extra", default="old")
p2.add_argument("--extra", type=int)
p2.add_argument("paths", nargs="*")
p2.register("type", "upper", str.upper)
p2.add_argument("--label", type="upper")
print(p2.parse_intermixed_args(["a", "--extra", "4", "b", "--label", "yes"]))
f=Path("argparse-virtual-fixture.txt")
f.write_text("--count\n6\nrun\nfile\n")
try:
    p.fromfile_prefix_chars="@"
    print(p.parse_args(["@"+str(f)]).count)
    with argparse.FileType("r")(str(f)) as infile:
        print(infile.readline().strip())
finally:
    f.unlink()
print(repr(argparse.FileType("w", encoding="utf-8")))
