import sys, inspect, types, contextlib, io
from pathlib import Path

def f(a:int,b=2,*args,c=3,**kw):
    return a,b,args,c,kw
class C:
    def f(self, a=2): return a
    def __getattr__(self, name):
        if name == "special": return 25
        raise AttributeError(name)
def g(): yield 1
print(isinstance(f,types.FunctionType), isinstance(C().f,types.MethodType), isinstance(g(),types.GeneratorType))
print(inspect.isgeneratorfunction(g), inspect.isgeneratorfunction(f), inspect.ismethod(C().f))
print(inspect.getfullargspec(f))
print(inspect.getcallargs(f,1,5,6,c=8,x=9))
print(inspect.getfullargspec(C().f).args)
print(inspect.getcallargs(C().f)['a'])
obj=C()
print(obj.special, getattr(obj,'special'), getattr(obj,'missing',9), hasattr(obj,'special'), hasattr(obj,'missing'))
print(inspect.getmodule(f) is sys.modules['__main__'], inspect.getmodulename(inspect.getfile(f)))
print(inspect.cleandoc("  hei\n    hello\n    world\n"))
with contextlib.redirect_stdout(io.StringIO()) as output:
    print('test',12)
    sys.stdout.write('yes')
    with contextlib.redirect_stdout(io.StringIO()) as other:
        print('inner')
    print(' again')
print(repr(output.getvalue()), repr(other.getvalue()))
print(sys.exc_info()[0])
try:
    1/0
except ZeroDivisionError as err:
    print(sys.exception() is err, sys.exc_info()[0] is ZeroDivisionError)
print(sys.getdefaultencoding(), sys.version_info.major)
p=Path('pyscratch-cd-test')
p.mkdir(exist_ok=True)
try:
    with contextlib.chdir(p):
        print(Path.cwd().name)
finally:
    p.rmdir()
D=types.new_class("D", (), {}, lambda ns: ns.update({'x': 7}))
print(D.x)
