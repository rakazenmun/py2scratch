from _enum import Enum


RESERVED_NCS = "reserved for NCS compatibility"
RFC_4122 = "specified in RFC 4122"
RESERVED_MICROSOFT = "reserved for Microsoft compatibility"
RESERVED_FUTURE = "reserved for future definition"


class SafeUUID(Enum):
    safe = 0
    unsafe = -1
    unknown = None


def _from_bytes(data):
    if len(data) != 16:
        raise ValueError("UUID bytes must contain 16 bytes")
    return int.from_bytes(data)


def _to_bytes(number):
    return number.to_bytes(16)


def _swap_fields(data):
    return bytes(list(reversed(data[:4])) + list(reversed(data[4:6])) + list(reversed(data[6:8])) + list(data[8:]))


class UUID:
    def __init__(self, hex=None, bytes=None, bytes_le=None, fields=None, int=None, version=None, *, is_safe=SafeUUID.unknown):
        if sum(value is not None for value in (hex, bytes, bytes_le, fields, int)) != 1:
            raise TypeError("specify exactly one UUID representation")
        if hex is not None:
            text = hex.removeprefix("urn:").removeprefix("uuid:").strip("{}").replace("-", "")
            if len(text) != 32 or not all(char in "0123456789abcdefABCDEF" for char in text):
                raise ValueError("badly formed hexadecimal UUID string")
            value = _parse_int(text, 16)
        elif bytes is not None:
            value = _from_bytes(bytes)
        elif bytes_le is not None:
            value = _from_bytes(_swap_fields(bytes_le))
        elif fields is not None:
            if len(fields) != 6:
                raise ValueError("UUID fields require six integers")
            value = 0
            for part, width in zip(fields, (32, 16, 16, 8, 8, 48)):
                if not 0 <= part < 1 << width:
                    raise ValueError("UUID field out of range")
                value = (value << width) | part
        else:
            value = int
        if not 0 <= value < (1 << 128):
            raise ValueError("UUID integer out of range")
        if version is not None:
            if not 1 <= version <= 5:
                raise ValueError("unsupported UUID version")
            value = (value & ~(0xf << 76) & ~(0x3 << 62)) | (version << 76) | (0x2 << 62)
        object.__setattr__(self, "int", value)
        object.__setattr__(self, "is_safe", is_safe)

    def __setattr__(self, name, value):
        raise TypeError("UUID objects are immutable")

    def __delattr__(self, name):
        raise TypeError("UUID objects are immutable")

    def __int__(self):
        return self.int

    def __hash__(self):
        return hash(self.int)

    def __str__(self):
        digits = self.hex
        return digits[:8] + "-" + digits[8:12] + "-" + digits[12:16] + "-" + digits[16:20] + "-" + digits[20:]

    def __repr__(self):
        return "UUID(" + repr(str(self)) + ")"

    def __eq__(self, other):
        return self.int == other.int if isinstance(other, UUID) else NotImplemented

    def __lt__(self, other):
        return self.int < other.int if isinstance(other, UUID) else NotImplemented

    def __le__(self, other):
        return self.int <= other.int if isinstance(other, UUID) else NotImplemented

    def __gt__(self, other):
        return self.int > other.int if isinstance(other, UUID) else NotImplemented

    def __ge__(self, other):
        return self.int >= other.int if isinstance(other, UUID) else NotImplemented

    @property
    def hex(self):
        return format(self.int, "032x")

    @property
    def bytes(self):
        return _to_bytes(self.int)

    @property
    def bytes_le(self):
        return _swap_fields(self.bytes)

    @property
    def time_low(self):
        return self.int >> 96

    @property
    def time_mid(self):
        return (self.int >> 80) & 0xffff

    @property
    def time_hi_version(self):
        return (self.int >> 64) & 0xffff

    @property
    def clock_seq_hi_variant(self):
        return (self.int >> 56) & 255

    @property
    def clock_seq_low(self):
        return (self.int >> 48) & 255

    @property
    def node(self):
        return self.int & ((1 << 48) - 1)

    @property
    def fields(self):
        return (self.time_low, self.time_mid, self.time_hi_version, self.clock_seq_hi_variant, self.clock_seq_low, self.node)

    @property
    def time(self):
        return ((self.time_hi_version & 0xfff) << 48) | (self.time_mid << 32) | self.time_low

    @property
    def clock_seq(self):
        return ((self.clock_seq_hi_variant & 0x3f) << 8) | self.clock_seq_low

    @property
    def urn(self):
        return "urn:uuid:" + str(self)

    @property
    def variant(self):
        first = self.clock_seq_hi_variant
        if not first & 128:
            return RESERVED_NCS
        if not first & 64:
            return RFC_4122
        return RESERVED_MICROSOFT if not first & 32 else RESERVED_FUTURE

    @property
    def version(self):
        return self.time_hi_version >> 12 if self.variant == RFC_4122 else None


def _name_bytes(namespace, name):
    return namespace.bytes + (name.encode("utf-8") if isinstance(name, str) else name)


def uuid3(namespace, name):
    from _uuid_name import md5_name
    return UUID(bytes=md5_name(_name_bytes(namespace, name)), version=3)


def uuid5(namespace, name):
    from _uuid_name import sha1_name
    return UUID(bytes=sha1_name(_name_bytes(namespace, name))[:16], version=5)


_parse_int = int
NAMESPACE_DNS = UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")
NAMESPACE_URL = UUID("6ba7b811-9dad-11d1-80b4-00c04fd430c8")
NAMESPACE_OID = UUID("6ba7b812-9dad-11d1-80b4-00c04fd430c8")
NAMESPACE_X500 = UUID("6ba7b814-9dad-11d1-80b4-00c04fd430c8")
