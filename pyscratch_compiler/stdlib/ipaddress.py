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
        return self._ip < other._ip

    def __le__(self, other):
        return self == other or self < other

    def __gt__(self, other):
        if not isinstance(other, _Address) or self.version != other.version:
            return NotImplemented
        return self._ip > other._ip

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
        return str(self) if self.version == 4 else _ipv6_text(self._ip, True)

    @property
    def reverse_pointer(self):
        if self.version == 4:
            return ".".join(reversed(str(self).split("."))) + ".in-addr.arpa"
        return ".".join(reversed(list(self.exploded.replace(":", "")))) + ".ip6.arpa"

    @property
    def is_multicast(self):
        return self._ip >> 28 == 14 if self.version == 4 else self._ip >> 120 == 255

    @property
    def is_unspecified(self):
        return self._ip == 0

    @property
    def is_loopback(self):
        return self._ip >> 24 == 127 if self.version == 4 else self._ip == 1

    @property
    def is_link_local(self):
        return self._ip >> 16 == 0xa9fe if self.version == 4 else self._ip >> 118 == 0x3fa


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

    def overlaps(self, other):
        return other.network_address in self or self.network_address in other

    def subnet_of(self, other):
        return self.version == other.version and self.network_address in other and self.broadcast_address in other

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
