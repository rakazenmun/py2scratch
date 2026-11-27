from collections import ChainMap, UserDict, UserList, UserString, Counter
from functools import wraps, cached_property, total_ordering, partialmethod, singledispatch, singledispatchmethod
import operator

a=[0,1,2,3,4]
a[1:3]=[7,8,9]
a[::2]=[5,6,7]
del a[1::2]
print(a, slice(None,None,-1).indices(4))
dictionary={"a":1}
same=dictionary
operator.ior(dictionary,{"b":2})
print(dictionary, same is dictionary, dictionary | {"a":3})
items={1,2,3}; other=items
operator.iand(items,{2,3,4})
print(sorted(items), items is other)
class Matrix:
    def __init__(self, x): self.x=x
    def __matmul__(self,other): return Matrix(self.x*other.x)
    def __imatmul__(self,other): self.x*=other.x;return self
m=Matrix(6)
print(operator.matmul(m,Matrix(7)).x, operator.imatmul(m,Matrix(2)) is m, m.x)
class Hint:
    def __length_hint__(self):return 4
print(operator.length_hint(Hint()), operator.call(sum,[1,2,3]))
m=ChainMap({"x":1},{"x":2,"y":3})
print(list(m), dict(m), m.get("y"), dict(m.new_child(z=4)), dict(m.parents))
m["y"]=9
print(m.maps)
u=UserDict({"a":1})
u|={"b":2}
print(u, u.copy(), type(u.copy()).__name__, u|{"a":4})
l=UserList([1,2,3]); l[1:]=[4,5,6];l*=2
print(l, l[1:3], l.copy(), l.index(6), type(l[1:]).__name__)
s=UserString("abc")
print(s[1:], s.upper(), s+UserString("x"), len(s), [str(c) for c in s])
c=Counter({"x":2,"y":-1})
print(+c,-c)
c+=Counter({"z":3})
print(c)
def source(value:int)->int:return value*2
source.flag="ready"
def decorate(f):
    @wraps(f)
    def inner(*args,**kwargs):return f(*args,**kwargs)
    return inner
func=decorate(source)
print(func(4),func.__name__,func.flag,func.__wrapped__ is source)
class Sample:
    def __init__(self): self.calls=0
    @cached_property
    def value(self):
        self.calls+=1
        return self.calls+10
    def pair(self, first, second=0):return first,second
    fixed=partialmethod(pair,3)
x=Sample()
print(x.value,x.value,x.calls,x.fixed(second=7),Sample.fixed(x,9))
x.value=99
print(x.value)
del x.value
print(x.value,x.calls)
class Positive:
    def __set_name__(self,owner,name):self.name="_"+name
    def __get__(self,instance,owner=None):return self if instance is None else getattr(instance,self.name)
    def __set__(self,instance,value):setattr(instance,self.name,abs(value))
    def __delete__(self,instance):delattr(instance,self.name)
class Model:
    item=Positive()
    @property
    def score(self):return self._score
    @score.setter
    def score(self,value):self._score=value+1
    @score.deleter
    def score(self):del self._score
model=Model()
model.item=-7
setattr(model,"score",4)
print(model.item,model.score,Model.item.name)
del model.item
delattr(model,"score")
print(hasattr(model,"_item"),hasattr(model,"_score"))
@total_ordering
class Number:
    def __init__(self,value):self.value=value
    def __eq__(self,other):return self.value==other.value
    def __lt__(self,other):return self.value<other.value
print(Number(1)<=Number(1),Number(2)>Number(1),Number(1)>=Number(2))
@singledispatch
def display(value):return "default"
@display.register(int)
def _(value):return "int "+str(value)
@display.register
def _(value:str):return "str "+value
print(display(2), display("x"), display([]), display.dispatch(bool)(True))
class Printer:
    @singledispatchmethod
    def visit(self,value):return "unknown"
    @visit.register(int)
    def _(self,value):return value+1
print(Printer().visit(3),Printer().visit("x"))
