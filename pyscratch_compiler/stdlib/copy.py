from copyreg import dispatch_table as _dispatch_table


class Error(Exception):
    pass


def copy(value, /):
    if isinstance(value, (str, bytes, bool, int, float, tuple, range)) or value is None or value is NotImplemented:
        return value
    if isinstance(value, (list, dict, set)):
        return value.copy()
    method = getattr(value, "__copy__", None)
    if method is not None:
        return method()
    reducer = _dispatch_table.get(type(value)) if _object_kind(value) == "instance" else None
    if reducer is not None:
        return _reconstruct(value, reducer(value), None)
    result = _plain_instance(value)
    if result is not value:
        for name, item in _instance_fields(value).items():
            object.__setattr__(result, name, item)
    return result


def deepcopy(value, memo=None, /):
    if isinstance(value, (str, bytes, bool, int, float, range)) or value is None or value is NotImplemented:
        return value
    if memo is None:
        memo = {}
    identity = id(value)
    if identity in memo:
        return memo[identity]
    if isinstance(value, list):
        result = []
        memo[identity] = result
        for item in value:
            result.append(deepcopy(item, memo))
    elif isinstance(value, dict):
        result = {}
        memo[identity] = result
        for key, item in value.items():
            result[deepcopy(key, memo)] = deepcopy(item, memo)
    elif isinstance(value, tuple):
        items = [deepcopy(item, memo) for item in value]
        if identity in memo:
            return memo[identity]
        if all(left is right for left, right in zip(value, items)):
            result = value
        elif type(value) is not tuple:
            result = type(value)(*items)
        else:
            result = tuple(items)
    elif isinstance(value, set):
        result = {deepcopy(item, memo) for item in value}
    else:
        method = getattr(value, "__deepcopy__", None)
        if method is not None:
            result = method(memo)
        else:
            reducer = _dispatch_table.get(type(value)) if _object_kind(value) == "instance" else None
            if reducer is not None:
                result = _reconstruct(value, reducer(value), memo)
            else:
                result = _plain_instance(value)
                if result is not value:
                    memo[identity] = result
                    for name, item in _instance_fields(value).items():
                        object.__setattr__(result, name, deepcopy(item, memo))
    memo[identity] = result
    return result

def _reconstruct(original, reduction, memo):
    if isinstance(reduction, str):
        return original
    if len(reduction) < 2 or len(reduction) > 5:
        raise Error("invalid reduction tuple")
    function, arguments = reduction[:2]
    if memo is not None:
        arguments = deepcopy(arguments, memo)
    result = function(*arguments)
    if memo is not None:
        memo[id(original)] = result
    state = reduction[2] if len(reduction) >= 3 else None
    if state is not None:
        if memo is not None:
            state = deepcopy(state, memo)
        setter = getattr(result, "__setstate__", None)
        if setter is not None:
            setter(state)
        else:
            if isinstance(state, tuple) and len(state) == 2:
                state, slots = state
            else:
                slots = None
            for attributes in (state, slots):
                if attributes:
                    for name, value in attributes.items():
                        object.__setattr__(result, name, value)
    if len(reduction) >= 4 and reduction[3] is not None:
        for value in reduction[3]:
            result.append(value if memo is None else deepcopy(value, memo))
    if len(reduction) >= 5 and reduction[4] is not None:
        for key, value in reduction[4]:
            if memo is not None:
                key, value = deepcopy(key, memo), deepcopy(value, memo)
            result[key] = value
    return result
