def _members(object):
    attributes = {}
    if _is_type(object) and hasattr(object, "__mro__"):
        for base in reversed(object.__mro__):
            attributes.update(_instance_fields(base))
    elif _object_kind(object) == "instance":
        for base in reversed(type(object).__mro__):
            attributes.update(_instance_fields(base))
    attributes.update(_instance_fields(object))
    return attributes


def getmembers(object, predicate=None):
    result = []
    for name in sorted(_members(object)):
        try:
            value = getattr(object, name)
        except AttributeError:
            continue
        if predicate is None or predicate(value):
            result.append((name, value))
    return result
