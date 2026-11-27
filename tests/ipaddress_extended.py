import ipaddress as ip
print(ip.IPV4LENGTH,ip.IPV6LENGTH)
for value in ("192.168.0.1","8.8.8.8","100.64.1.2","192.0.0.9","192.0.0.8","240.0.0.1","::ffff:192.168.0.1","::ffff:127.0.0.1","::ffff:224.0.0.1","2001:db8::1","2001:3::1","2001:4860::1","fec0::1"):
    a=ip.ip_address(value)
    print(a,a.is_private,a.is_global,a.is_reserved,a.is_loopback,a.is_multicast,a.is_link_local)
for value in ("192.168.1.0/24","192.0.0.0/24","100.64.0.0/10","127.0.0.0/8","fe80::/64","fec0::/64"):
    n=ip.ip_network(value)
    print(n,n.is_private,n.is_global,n.is_reserved,n.is_loopback,n.is_link_local)
print(ip.IPv6Address("2002:c000:0204::1").sixtofour)
print(tuple(map(str,ip.IPv6Address("2001:0000:4136:e378:8000:63bf:3fff:fdd2").teredo)))
print(ip.IPv6Address("::ffff:192.0.2.1").exploded)
print(ip.IPv6Address("::ffff:192.0.2.1").reverse_pointer)
print(format(ip.ip_address("192.168.0.1"),"b"))
print(format(ip.ip_address("2001:db8::1"),"#_X"))
print(ip.ip_network("192.0.2.0/24").compare_networks(ip.ip_network("192.0.2.0/25")))
print(ip.IPv4Interface("192.0.2.1/24").exploded)
print([str(x) for x in sorted([ip.ip_address("192.0.2.1"),ip.ip_network("192.0.2.0/24"),ip.ip_address("192.0.2.0"),ip.ip_address("::1")],key=ip.get_mixed_type_key)])
