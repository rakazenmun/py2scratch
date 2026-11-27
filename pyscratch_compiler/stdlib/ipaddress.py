IPV4LENGTH = 32
IPV6LENGTH = 128

class AddressValueError(ValueError):
    pass


class NetmaskValueError(ValueError):
    pass


def _int_to_bytes(number, size):
    return bytes((number >> shift) & 255 for shift in range((size - 1) * 8, -1, -8))


def _bytes_to_int(data, size):
    if len(data) != size:
        raise AddressValueError("incorrect packed address length")
    result = 0
    for item in data:
        result = (result << 8) | item
    return result


def _ipv4_number(text):
    parts = text.split(".")
    if len(parts) != 4:
        raise AddressValueError("expected four octets")
    result = 0
    for part in parts:
        if not part or len(part) > 3 or not all(char in "0123456789" for char in part) or (len(part) > 1 and part[0] == "0"):
            raise AddressValueError("invalid IPv4 octet")
        number = int(part)
        if number > 255:
            raise AddressValueError("IPv4 octet out of range")
        result = (result << 8) | number
    return result


def _ipv4_text(number):
    return ".".join(str((number >> shift) & 255) for shift in (24, 16, 8, 0))


def _ipv6_number(text):
    if "." in text:
        boundary = text.rfind(":")
        if boundary < 0:
            raise AddressValueError("embedded IPv4 requires IPv6 groups")
        embedded = _ipv4_number(text[boundary + 1:])
        text = text[:boundary + 1] + format(embedded >> 16, "x") + ":" + format(embedded & 65535, "x")
    if "::" in text:
        halves = text.split("::")
        if len(halves) != 2:
            raise AddressValueError("multiple compressed groups")
        left = halves[0].split(":") if halves[0] else []
        right = halves[1].split(":") if halves[1] else []
        if len(left) + len(right) >= 8:
            raise AddressValueError("too many IPv6 groups")
        parts = left + ["0"] * (8 - len(left) - len(right)) + right
    else:
        parts = text.split(":")
    if len(parts) != 8:
        raise AddressValueError("IPv6 requires eight groups")
    number = 0
    for part in parts:
        if not part or len(part) > 4 or not all(char in "0123456789abcdefABCDEF" for char in part):
            raise AddressValueError("invalid IPv6 group")
        number = (number << 16) | int(part, 16)
    return number


def _ipv6_text(number, exploded=False):
    groups = [(number >> shift) & 65535 for shift in range(112, -1, -16)]
    if exploded:
        return ":".join(format(group, "04x") for group in groups)
    start, length = 0, 0
    index = 0
    while index < 8:
        if groups[index]:
            index += 1
            continue
        end = index + 1
        while end < 8 and not groups[end]:
            end += 1
        if end - index > length:
            start, length = index, end - index
        index = end
    parts = [format(group, "x") for group in groups]
    if length < 2:
        return ":".join(parts)
    return ":".join(parts[:start]) + "::" + ":".join(parts[start + length:])


_v4_private = ((0, 24), (10, 24), (127, 24), (43518, 16), (2753, 20), (12582912, 8), (1610612821, 1), (12582914, 8), (49320, 16), (25353, 17), (12989284, 8), (13303921, 8), (15, 28), (4294967295, 0))

_v4_exceptions = ((3221225481, 0), (3221225482, 0))

_v4_reserved = ((15, 28),)

_v6_private = ((1, 0), (0, 0), (65535, 32), (433785077761, 80), (72057594037927936, 64), (1048704, 105), (536939960, 96), (8194, 112), (262128, 108), (126, 121), (1018, 118))

_v6_exceptions = ((42540488241204005274814694018844196865, 0), (42540488241204005274814694018844196866, 0), (536936451, 96), (35188667318546, 80), (33558530, 100), (33558531, 100))

_v6_reserved = ((0, 120), (1, 120), (1, 121), (1, 122), (1, 123), (1, 124), (2, 125), (3, 125), (4, 125), (5, 125), (6, 125), (14, 124), (30, 123), (62, 122), (508, 119))

def _within(number, ranges):
    return any(number >> shift == prefix for prefix, shift in ranges)


class _Address:
    def __init__(self, address):
        self._scope_id = None
        if isinstance(address, int):
            self._ip = address
        elif isinstance(address, bytes):
            self._ip = _bytes_to_int(address, self.max_prefixlen // 8)
        else:
            text = str(address)
            if self.version == 6:
                if "%" in text:
                    text, scope = text.split("%", 1)
                    if not scope or "%" in scope:
                        raise AddressValueError("invalid scope id")
                    self._scope_id = scope
                self._ip = _ipv6_number(text)
            else:
                self._ip = _ipv4_number(text)
        if not 0 <= self._ip < (1 << self.max_prefixlen):
            raise AddressValueError("address out of range")

    def __int__(self):
        return self._ip

    def __str__(self):
        if self.version == 6 and self._ip >> 32 == 0xffff:
            text = "::ffff:" + _ipv4_text(self._ip & 0xffffffff)
        else:
            text = _ipv4_text(self._ip) if self.version == 4 else _ipv6_text(self._ip)
        return text + "%" + self._scope_id if self._scope_id is not None else text

    def __repr__(self):
        return type(self).__name__ + "(" + repr(str(self)) + ")"

    def __eq__(self, other):
        if not isinstance(other, _Address):
            return NotImplemented
        return self.version == other.version and self._ip == other._ip and self._scope_id == other._scope_id and type(self) is type(other)

    def __lt__(self, other):
        if not isinstance(other, _Address) or self.version != other.version:
            return NotImplemented
        if isinstance(other, _Interface) and not isinstance(self, _Interface):
            return True
        return self._ip < other._ip

    def __le__(self, other):
        return self == other or self < other

    def __gt__(self, other):
        if not isinstance(other, _Address) or self.version != other.version:
            return NotImplemented
        return other < self

    def __ge__(self, other):
        return self == other or self > other

    def __add__(self, value):
        if not isinstance(value, int):
            return NotImplemented
        return type(self)(self._ip + value)

    def __sub__(self, value):
        if not isinstance(value, int):
            return NotImplemented
        return type(self)(self._ip - value)

    @property
    def packed(self):
        return _int_to_bytes(self._ip, self.max_prefixlen // 8)

    @property
    def compressed(self):
        return str(self)

    @property
    def exploded(self):
        if self.version == 4:
            return str(self)
        if self._scope_id is not None:
            raise AddressValueError("scoped address cannot be exploded")
        if self._ip >> 32 == 0xffff:
            return "0000:0000:0000:0000:0000:ffff:" + _ipv4_text(self._ip & 0xffffffff)
        return _ipv6_text(self._ip, True)

    @property
    def reverse_pointer(self):
        if self.version == 4:
            return ".".join(reversed(str(self).split("."))) + ".in-addr.arpa"
        if self._scope_id is not None:
            raise AddressValueError("scoped address has no reverse pointer")
        return ".".join(reversed(list(_ipv6_text(self._ip, True).replace(":", "")))) + ".ip6.arpa"

    @property
    def is_multicast(self):
        if self.version == 6 and self.ipv4_mapped is not None:
            return self.ipv4_mapped.is_multicast
        return self._ip >> 28 == 14 if self.version == 4 else self._ip >> 120 == 255

    @property
    def is_unspecified(self):
        if self.version == 6 and self.ipv4_mapped is not None:
            return self.ipv4_mapped.is_unspecified
        return self._ip == 0

    @property
    def is_loopback(self):
        if self.version == 6 and self.ipv4_mapped is not None:
            return self.ipv4_mapped.is_loopback
        return self._ip >> 24 == 127 if self.version == 4 else self._ip == 1

    @property
    def is_link_local(self):
        if self.version == 6 and self.ipv4_mapped is not None:
            return self.ipv4_mapped.is_link_local
        return self._ip >> 16 == 0xa9fe if self.version == 4 else self._ip >> 118 == 0x3fa


    @property
    def is_private(self):
        if self.version == 4:
            return _within(self._ip, _v4_private) and not _within(self._ip, _v4_exceptions)
        if self.ipv4_mapped is not None:
            return self.ipv4_mapped.is_private
        return _within(self._ip, _v6_private) and not _within(self._ip, _v6_exceptions)

    @property
    def is_global(self):
        if self.version == 4:
            return self._ip >> 22 != (0x64400000 >> 22) and not self.is_private
        if self.ipv4_mapped is not None:
            return self.ipv4_mapped.is_global
        return not self.is_private

    @property
    def is_reserved(self):
        if self.version == 4:
            return _within(self._ip, _v4_reserved)
        if self.ipv4_mapped is not None:
            return self.ipv4_mapped.is_reserved
        return _within(self._ip, _v6_reserved)

    def __format__(self, spec):
        if not spec or spec.endswith("s"):
            return format(str(self), spec)
        fmt = spec[-1]
        prefix = "#" if spec.startswith("#") else ""
        grouped = "_" if "_" in spec else ""
        if spec != prefix + grouped + fmt or fmt not in ("b","x","X","n"):
            raise TypeError("unsupported address format")
        if fmt == "n":
            fmt = "b" if self.version == 4 else "x"
        width = self.max_prefixlen if fmt == "b" else self.max_prefixlen // 4
        if grouped:
            width += width // 4 - 1
        if prefix:
            width += 2
        return format(self._ip, prefix + "0" + str(width) + grouped + fmt)

    def __hash__(self):
        return hash((self._ip, self._scope_id))


class IPv4Address(_Address):
    version = 4
    max_prefixlen = 32


class IPv6Address(_Address):
    version = 6
    max_prefixlen = 128

    @property
    def scope_id(self):
        return self._scope_id

    @property
    def ipv4_mapped(self):
        if self._ip >> 32 == 0xffff:
            return IPv4Address(self._ip & 0xffffffff)
        return None

    @property
    def is_site_local(self):
        return self._ip >> 118 == 0x3fb

    @property
    def teredo(self):
        if self._ip >> 96 != 0x20010000:
            return None
        return IPv4Address((self._ip >> 64) & 0xffffffff), IPv4Address(~self._ip & 0xffffffff)

    @property
    def sixtofour(self):
        return IPv4Address((self._ip >> 80) & 0xffffffff) if self._ip >> 112 == 0x2002 else None


def ip_address(address):
    try:
        return IPv4Address(address)
    except AddressValueError:
        pass
    try:
        return IPv6Address(address)
    except AddressValueError:
        raise ValueError("input is neither an IPv4 nor IPv6 address")


def _prefix(value, bits):
    if isinstance(value, str):
        if value and all(char in "0123456789" for char in value):
            value = int(value)
        elif bits == 32:
            mask = _ipv4_number(value)
            if mask and not mask & (1 << 31):
                mask ^= (1 << bits) - 1
            prefix = mask.bit_count()
            if mask != ((1 << prefix) - 1) << (bits - prefix):
                raise NetmaskValueError("noncontiguous mask")
            value = prefix
        else:
            raise NetmaskValueError("invalid prefix length")
    if not isinstance(value, int) or not 0 <= value <= bits:
        raise NetmaskValueError("invalid prefix length")
    return value


def _split_network(address, bits):
    if isinstance(address, tuple):
        if len(address) != 2:
            raise AddressValueError("network tuple requires address and prefix")
        addr, prefix = address
    elif isinstance(address, str) and "/" in address:
        addr, prefix = address.split("/", 1)
    else:
        addr, prefix = address, bits
    return addr, _prefix(prefix, bits)


class _Network:
    def __init__(self, address, strict=True):
        addr, self.prefixlen = _split_network(address, self.max_prefixlen)
        numeric = int(self._address_type(addr))
        hostmask = (1 << (self.max_prefixlen - self.prefixlen)) - 1
        base = numeric & ~hostmask
        if strict and base != numeric:
            raise ValueError("network has host bits set")
        self.network_address = self._address_type(base)
        self.broadcast_address = self._address_type(base | hostmask)
        self.netmask = self._address_type(((1 << self.max_prefixlen) - 1) ^ hostmask)
        self.hostmask = self._address_type(hostmask)
        self.num_addresses = 1 << (self.max_prefixlen - self.prefixlen)

    def __str__(self):
        return str(self.network_address) + "/" + str(self.prefixlen)

    def __repr__(self):
        return type(self).__name__ + "(" + repr(str(self)) + ")"

    def __eq__(self, other):
        return isinstance(other, _Network) and self.version == other.version and self.network_address == other.network_address and self.prefixlen == other.prefixlen

    def __lt__(self, other):
        if not isinstance(other, _Network) or self.version != other.version:
            return NotImplemented
        return (int(self.network_address), self.prefixlen) < (int(other.network_address), other.prefixlen)

    def __contains__(self, other):
        return isinstance(other, _Address) and self.version == other.version and int(self.network_address) <= int(other) <= int(self.broadcast_address)

    def __iter__(self):
        start = int(self.network_address)
        for value in range(start, int(self.broadcast_address) + 1):
            yield self._address_type(value)

    def __getitem__(self, index):
        if index < 0:
            index += self.num_addresses
        if not 0 <= index < self.num_addresses:
            raise IndexError("address index out of range")
        return self.network_address + index

    def hosts(self):
        start = int(self.network_address)
        stop = int(self.broadcast_address)
        if self.num_addresses > 2:
            start += 1
            stop -= (1 if self.version == 4 else 0)
        for value in range(start, stop + 1):
            yield self._address_type(value)

    @property
    def with_prefixlen(self):
        return str(self)

    @property
    def compressed(self):
        return str(self)

    @property
    def exploded(self):
        return self.network_address.exploded + "/" + str(self.prefixlen)

    @property
    def with_netmask(self):
        return str(self.network_address) + "/" + str(self.netmask)

    @property
    def with_hostmask(self):
        return str(self.network_address) + "/" + str(self.hostmask)

    def __le__(self, other):
        return self == other or self < other

    def __gt__(self, other):
        return other < self

    def __ge__(self, other):
        return self == other or other < self

    def __hash__(self):
        return hash(int(self.network_address) ^ int(self.netmask))

    def compare_networks(self, other):
        if not isinstance(other, _Network) or self.version != other.version:
            raise TypeError("different network versions")
        a, b = (int(self.network_address), self.prefixlen), (int(other.network_address), other.prefixlen)
        return (a > b) - (a < b)

    @property
    def reverse_pointer(self):
        if self.version == 4:
            return ".".join(reversed(str(self).split("."))) + ".in-addr.arpa"
        return ".".join(reversed(list(self.exploded.replace(":", "")))) + ".ip6.arpa"

    @property
    def is_private(self):
        start, stop = int(self.network_address), int(self.broadcast_address)
        private, exceptions = (_v4_private, _v4_exceptions) if self.version == 4 else (_v6_private, _v6_exceptions)
        return any(start >> shift == prefix and stop >> shift == prefix for prefix, shift in private) and not any(start >> shift == prefix or stop >> shift == prefix for prefix, shift in exceptions)

    @property
    def is_global(self):
        if self.version == 4 and int(self.network_address) >> 22 == (0x64400000 >> 22) and int(self.broadcast_address) >> 22 == (0x64400000 >> 22):
            return False
        return not self.is_private

    @property
    def is_reserved(self):
        return self.network_address.is_reserved and self.broadcast_address.is_reserved

    @property
    def is_loopback(self):
        return self.network_address.is_loopback and self.broadcast_address.is_loopback

    @property
    def is_link_local(self):
        return self.network_address.is_link_local and self.broadcast_address.is_link_local

    @property
    def is_multicast(self):
        return self.network_address.is_multicast and self.broadcast_address.is_multicast

    @property
    def is_unspecified(self):
        return self.network_address.is_unspecified and self.broadcast_address.is_unspecified

    def overlaps(self, other):
        return other.network_address in self or self.network_address in other

    def subnet_of(self, other):
        if not isinstance(other, _Network) or self.version != other.version:
            raise TypeError("different network versions")
        return self.network_address in other and self.broadcast_address in other

    def supernet_of(self, other):
        return other.subnet_of(self)

    def subnets(self, prefixlen_diff=1, new_prefix=None):
        if new_prefix is not None:
            prefixlen_diff = new_prefix - self.prefixlen
        prefix = self.prefixlen + prefixlen_diff
        if self.prefixlen == self.max_prefixlen:
            yield self
            return
        if not self.prefixlen <= prefix <= self.max_prefixlen:
            raise ValueError("invalid subnet prefix")
        size = 1 << (self.max_prefixlen - prefix)
        for value in range(int(self.network_address), int(self.broadcast_address) + 1, size):
            yield type(self)((value, prefix))

    def supernet(self, prefixlen_diff=1, new_prefix=None):
        if self.prefixlen == 0:
            return self
        prefix = self.prefixlen - prefixlen_diff if new_prefix is None else new_prefix
        if not 0 <= prefix <= self.prefixlen:
            raise ValueError("invalid supernet prefix")
        return type(self)((int(self.network_address), prefix), strict=False)

    def address_exclude(self, other):
        if not other.subnet_of(self):
            raise ValueError("excluded network is not contained")
        current = self
        while current != other:
            left, right = tuple(current.subnets())
            if other.subnet_of(left):
                yield right
                current = left
            else:
                yield left
                current = right


class IPv4Network(_Network):
    _address_type = IPv4Address
    version = 4
    max_prefixlen = 32


class IPv6Network(_Network):
    _address_type = IPv6Address
    version = 6
    max_prefixlen = 128

    @property
    def is_site_local(self):
        return self.network_address.is_site_local and self.broadcast_address.is_site_local


def ip_network(address, strict=True):
    try:
        return IPv4Network(address, strict)
    except ValueError:
        pass
    try:
        return IPv6Network(address, strict)
    except ValueError:
        raise ValueError("input is neither an IPv4 nor IPv6 network")


class _Interface:
    def _initialize(self, address):
        addr, prefix = _split_network(address, self.max_prefixlen)
        self.ip = self._address_type(addr)
        self.network = self._network_type((int(self.ip), prefix), strict=False)
        self.netmask = self.network.netmask
        self.hostmask = self.network.hostmask
        self.prefixlen = prefix
        self._ip = int(self.ip)
        self._scope_id = getattr(self.ip, "scope_id", None)

    def __str__(self):
        return self.with_prefixlen

    @property
    def with_prefixlen(self):
        return str(self.ip) + "/" + str(self.prefixlen)

    @property
    def with_netmask(self):
        return str(self.ip) + "/" + str(self.netmask)

    @property
    def with_hostmask(self):
        return str(self.ip) + "/" + str(self.hostmask)

    def __eq__(self, other):
        return type(self) is type(other) and self.ip == other.ip and self.network == other.network

    def __lt__(self, other):
        if not isinstance(other, _Address) or self.version != other.version:
            return NotImplemented
        if not isinstance(other, _Interface):
            return False
        return self.network < other.network or self.network == other.network and self.ip < other.ip

    def __hash__(self):
        return hash((self._ip, self.prefixlen, int(self.network.network_address)))

    @property
    def exploded(self):
        return self.ip.exploded + "/" + str(self.prefixlen)

    @property
    def reverse_pointer(self):
        if self.version == 4:
            return ".".join(reversed(str(self).split("."))) + ".in-addr.arpa"
        return ".".join(reversed(list(self.exploded.replace(":", "")))) + ".ip6.arpa"



class IPv4Interface(_Interface, IPv4Address):
    _address_type = IPv4Address
    _network_type = IPv4Network

    def __init__(self, address):
        self._initialize(address)


class IPv6Interface(_Interface, IPv6Address):
    _address_type = IPv6Address
    _network_type = IPv6Network

    def __init__(self, address):
        self._initialize(address)


def ip_interface(address):
    try:
        return IPv4Interface(address)
    except ValueError:
        pass
    try:
        return IPv6Interface(address)
    except ValueError:
        raise ValueError("input is neither an IPv4 nor IPv6 interface")


def summarize_address_range(first, last):
    if first.version != last.version or int(first) > int(last):
        raise ValueError("invalid address range")
    constructor = IPv4Network if first.version == 4 else IPv6Network
    bits = first.max_prefixlen
    start, stop = int(first), int(last)
    while start <= stop:
        trailing = (start & -start).bit_length() - 1 if start else bits
        size = min(trailing, (stop - start + 1).bit_length() - 1)
        yield constructor((start, bits - size))
        start += 1 << size


def collapse_addresses(addresses):
    networks = []
    for address in addresses:
        if isinstance(address, _Address):
            address = (IPv4Network if address.version == 4 else IPv6Network)((int(address), address.max_prefixlen))
        networks.append(address)
    if not networks:
        return
    version = networks[0].version
    if any(network.version != version for network in networks):
        raise TypeError("different address versions")
    ordered = sorted(networks, key=lambda item: int(item.network_address))
    start, stop = ordered[0].network_address, ordered[0].broadcast_address
    for network in ordered[1:]:
        if int(network.network_address) <= int(stop) + 1:
            if network.broadcast_address > stop:
                stop = network.broadcast_address
        else:
            yield from summarize_address_range(start, stop)
            start, stop = network.network_address, network.broadcast_address
    yield from summarize_address_range(start, stop)


def v4_int_to_packed(address):
    return IPv4Address(address).packed


def v6_int_to_packed(address):
    return IPv6Address(address).packed


def get_mixed_type_key(obj):
    # numeric keys preserve mixed ordering without requiring address comparisons inside tuples
    if isinstance(obj, _Network):
        return obj.version, 0, int(obj.network_address), 1, obj.prefixlen
    if isinstance(obj, _Interface):
        return obj.version, 1, int(obj.network.network_address), obj.prefixlen, int(obj.ip)
    if isinstance(obj, _Address):
        return obj.version, 0, int(obj), 0
    return NotImplemented
