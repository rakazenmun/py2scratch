import uuid


def show(factory, namespace, name):
    value = factory(namespace, name)
    print(str(value), value.version, value.variant, value.is_safe.name)
    restored = uuid.UUID(bytes_le=value.bytes_le, is_safe=uuid.SafeUUID.safe)
    assert restored == value and restored.is_safe is uuid.SafeUUID.safe
    assert hash(value) == hash(value.int)


show(uuid.uuid3, uuid.NAMESPACE_DNS, "python.org")
show(uuid.uuid5, uuid.NAMESPACE_DNS, "python.org")
show(uuid.uuid5, uuid.NAMESPACE_URL, "https://example.com/é/" + "parts" * 11)
show(uuid.uuid3, uuid.NAMESPACE_OID, b"namespace-" + b"value" * 12)
print(uuid.UUID(int=0).is_safe is uuid.SafeUUID.unknown)
try:
    uuid.NAMESPACE_X500.int = 7
except TypeError:
    print("immutable")
