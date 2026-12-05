from types import MappingProxyType as _MappingProxyType

_missing = object()


class auto:
    def __init__(self):
        pass


class member:
    def __init__(self, value):
        self.value = value


class nonmember:
    def __init__(self, value):
        self.value = value


class Enum:
    _enum_kind = "object"
    _enum_map = {}
    _enum_order = []

    @classmethod
    def __init_subclass__(cls):
        for base in cls.__mro__[1:]:
            if getattr(base, "_enum_order", []):
                raise TypeError("an enumeration with members cannot be extended")
        attributes = _instance_fields(cls)
        ignored = attributes.get("_ignore_", [])
        if isinstance(ignored, str):
            ignored = ignored.replace(",", " ").split()
        mapping = {}
        ordered = []
        values = []
        for name, value in attributes.items():
            if name in ignored:
                delattr(cls, name)
                continue
            if name.startswith("_"):
                continue
            if isinstance(value, nonmember):
                setattr(cls, name, value.value)
                continue
            if isinstance(value, member):
                value = value.value
            elif callable(value) or _object_kind(value) in ("property", "classmethod", "staticmethod"):
                continue
            if isinstance(value, auto):
                generate = getattr(cls, "_generate_next_value_", None)
                if generate is not None:
                    value = generate(name, 1, len(values), list(values))
                elif cls._enum_kind == "str":
                    value = name.lower()
                else:
                    integers = [item for item in values if isinstance(item, int)]
                    value = max(integers, default=0) + 1
            if cls._enum_kind == "int" and not isinstance(value, int):
                value = int(value)
            if cls._enum_kind == "str" and not isinstance(value, str):
                raise TypeError("StrEnum members must be strings")
            existing = next((item for item in ordered if item.value == value), None)
            item = _enum_allocate(cls, value, name) if existing is None else existing
            if existing is None:
                ordered.append(item)
                values.append(value)
            mapping[name] = item
            setattr(cls, name, item)
        cls._enum_map = mapping
        cls._enum_order = ordered
        cls.__members__ = _MappingProxyType(mapping)

    @classmethod
    def _enum_call(cls, value, names=None, *, module=None, qualname=None, type=None, start=1):
        if names is not None:
            if cls._enum_order:
                raise TypeError("cannot extend an enumeration")
            if type is not None:
                raise NotImplementedError("functional enum mixins are unsupported")
            if isinstance(names, str):
                names = names.replace(",", " ").split()
            if hasattr(names, "items"):
                entries = list(names.items())
            else:
                names = list(names)
                if names and isinstance(names[0], str):
                    entries = [(name, name.lower() if cls._enum_kind == "str" else start + index)
                               for index, name in enumerate(names)]
                else:
                    entries = names
            attributes = dict(entries)
            if module is not None:
                attributes["__module__"] = module
            if qualname is not None:
                attributes["__qualname__"] = qualname
            return _type_constructor(value, (cls,), attributes)
        if isinstance(value, cls):
            return value
        for item in cls._enum_order:
            if item.value == value:
                return item
        result = cls._missing_(value)
        if result is not None:
            if not isinstance(result, cls):
                raise TypeError("_missing_ must return a member or None")
            return result
        raise ValueError(repr(value) + " is not a valid " + cls.__name__)

    @classmethod
    def _missing_(cls, value):
        return None

    @classmethod
    def __class_getitem__(cls, name):
        return cls._enum_map[name]

    @classmethod
    def _enum_iter(cls):
        return iter(cls._enum_order)

    @classmethod
    def _enum_len(cls):
        return len(cls._enum_order)

    @classmethod
    def _enum_contains(cls, value):
        return isinstance(value, cls) or any(item.value == value for item in cls._enum_order)

    @classmethod
    def _enum_bool(cls):
        return True

    @property
    def name(self):
        return self._name_

    @property
    def value(self):
        return self._value_

    def __repr__(self):
        return "<" + type(self).__name__ + "." + self.name + ": " + repr(self.value) + ">"

    def __str__(self):
        return type(self).__name__ + "." + self.name


_type_constructor = type


class IntEnum(Enum):
    _enum_kind = "int"

    @classmethod
    def from_bytes(cls, /, bytes, byteorder="big", *, signed=False):
        return cls(int.from_bytes(bytes, byteorder, signed=signed))

    def __str__(self):
        return str(self.value)


_enum_base(IntEnum, int)


class StrEnum(Enum):
    _enum_kind = "str"

    def __str__(self):
        return self.value


_enum_base(StrEnum, str)


def unique(enumeration):
    aliases = [(name, item.name) for name, item in enumeration.__members__.items() if name != item.name]
    if aliases:
        raise ValueError("duplicate enum names")
    return enumeration


class IntFlag(IntEnum):
    @classmethod
    def _missing_(cls, value):
        if not isinstance(value, int):
            return None
        mask = 0
        for member in cls:
            mask |= member.value
        if value < 0:
            value &= (1 << mask.bit_length()) - 1
        labels = [member.name for member in cls if member.value > 0 and value & member.value == member.value]
        missing = value & ~mask
        if missing:
            labels.append(hex(missing))
        name = "|".join(labels) if labels else None
        return _enum_allocate(cls, value, name)

    def __or__(self, other):
        return type(self)(int(self) | int(other))

    __ror__ = __or__

    def __and__(self, other):
        return type(self)(int(self) & int(other))

    __rand__ = __and__

    def __xor__(self, other):
        return type(self)(int(self) ^ int(other))

    __rxor__ = __xor__

    def __invert__(self):
        mask = 0
        for member in type(self):
            mask |= member.value
        return type(self)(mask & ~int(self))
