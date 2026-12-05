"""Link program data and Scratch-block runtime procedures into a self-contained project."""

import ast
from pathlib import Path

from .input_project import input_alphabet, utf16_units
from .python_bytecode import MATH_EXPORTS, NATIVE_EXPORTS, string_encoding
from .text_data import (CASE_METHODS, CASED_PREDICATES, TEXT_MASKS, character_ranges, unicode_case_data,
                        unicode_property_data, stringprep_data)


EXCEPTIONS = {
    "BaseException": None, "Exception": "BaseException", "ArithmeticError": "Exception",
    "LookupError": "Exception", "IndexError": "LookupError", "KeyError": "LookupError",
    "ValueError": "Exception", "TypeError": "Exception", "NameError": "Exception",
    "UnboundLocalError": "NameError", "AttributeError": "Exception", "RuntimeError": "Exception",
    "RecursionError": "RuntimeError", "NotImplementedError": "RuntimeError",
    "ZeroDivisionError": "ArithmeticError", "OverflowError": "ArithmeticError",
    "StopIteration": "Exception", "AssertionError": "Exception",
    "GeneratorExit": "BaseException", "KeyboardInterrupt": "BaseException", "ImportError": "Exception",
    "UnicodeError": "ValueError", "UnicodeDecodeError": "UnicodeError", "UnicodeEncodeError": "UnicodeError",
    "EOFError": "Exception", "OSError": "Exception", "SystemExit": "BaseException",
    "FileNotFoundError": "OSError", "FileExistsError": "OSError", "IsADirectoryError": "OSError",
    "NotADirectoryError": "OSError", "PermissionError": "OSError", "InterruptedError": "OSError",
    "BlockingIOError": "OSError",
    "SyntaxError": "Exception", "IndentationError": "SyntaxError", "TabError": "IndentationError",
    "Warning": "Exception", "UserWarning": "Warning", "DeprecationWarning": "Warning",
    "PendingDeprecationWarning": "Warning", "RuntimeWarning": "Warning", "SyntaxWarning": "Warning",
    "FutureWarning": "Warning", "ImportWarning": "Warning", "UnicodeWarning": "Warning",
    "ResourceWarning": "Warning", "BytesWarning": "Warning",
}
BUILTIN_TYPES = ("bool", "int", "float", "str", "list", "tuple", "set", "dict", "range", "bytes", "slice", "type", "NoneType", "function", "method", "generator", "module", "builtin_function_or_method", "NotImplementedType", "code", "frame", "traceback", "method_descriptor")
NATIVES = (*BUILTIN_TYPES, "print", "len", "iter", "next", "abs", "isinstance", "issubclass", "super",
           "staticmethod", "classmethod", "property")
METHODS = {
    "list:append": "append", "list:pop": "pop_list", "list:extend": "extend", "list:clear": "clear",
    "list:insert": "insert_list", "list:_appendleft": "append_left", "list:_popleft": "pop_left",
    "int:bit_length": "bit_length", "bool:bit_length": "bit_length",
    "int:bit_count": "bit_count", "bool:bit_count": "bit_count",
    "int:as_integer_ratio": "integer_ratio", "bool:as_integer_ratio": "integer_ratio",
    "int:is_integer": "is_integer", "bool:is_integer": "is_integer",
    "float:as_integer_ratio": "integer_ratio", "float:is_integer": "is_integer",
    "dict:get": "get", "dict:keys": "keys", "dict:values": "values", "dict:items": "items",
    "dict:clear": "clear", "set:add": "add", "set:clear": "clear", "set:remove": "remove_set",
    "property:getter": "property.getter", "property:setter": "property.setter", "property:deleter": "property.deleter",
    "generator:send": "send", "generator:throw": "throw_generator", "generator:close": "close_generator",
    **{f"str:{name}": name for name in (*TEXT_MASKS, *CASE_METHODS, *CASED_PREDICATES, "isidentifier")},
}
PYTHON_METHODS = {
    **{f"list:{name}": f"_list_{name}" for name in ("sort", "copy", "reverse", "count", "index", "remove")},
    **{f"str:{name}": f"_str_{name}" for name in (
        "split", "splitlines", "strip", "lstrip", "rstrip", "join", "find", "index", "startswith", "endswith",
        "replace", "partition", "rpartition", "rfind", "rindex", "count", "removeprefix", "removesuffix",
        "expandtabs", "ljust", "rjust", "center", "zfill", "rsplit", "translate", "format", "format_map",
    )},
    **{f"dict:{name}": f"_dict_{name}" for name in ("pop", "setdefault", "copy", "update")},
    "tuple:count": "_list_count", "tuple:index": "_list_index",
    "slice:indices": "_slice_indices",
    "exception:add_note": "_exception_add_note", "exception:with_traceback": "_exception_with_traceback",
    **{f"{kind}:{name}": f"_int_{name}" for kind in ("int", "bool") for name in ("conjugate", "to_bytes")},
    **{f"{kind}:from_bytes": f"_{kind}_from_bytes" for kind in ("int", "bool")},
    **{f"native:{kind}.from_bytes": f"_{kind}_from_bytes" for kind in ("int", "bool")},
    "bytes:split": "_bytes_split", "bytes:decode": "_decode_bytes", "str:encode": "_encode_text",
    "native:str.maketrans": "_str_maketrans",
    "bytes:hex": "_bytes_hex", "native:bytes.fromhex": "_bytes_fromhex",
    **{f"set:{name}": f"_set_{name}" for name in ("union", "intersection", "difference", "symmetric_difference",
                                                "issubset", "issuperset", "isdisjoint", "copy")},
    "set:update": "_set_update", "set:discard": "_set_discard",
}
NATIVE_PROPERTIES = {
    f"{kind}:{name}": value
    for kind in ("int", "bool")
    for name, value in {"numerator": "number", "real": "number", "denominator": "one", "imag": "zero"}.items()
}
TEMPLATE_DIRECTORY = Path(__file__).resolve().parent
BINARY_PROTOCOLS = {
    "+": "add", "-": "sub", "*": "mul", "@": "matmul", "/": "truediv", "//": "floordiv",
    "%": "mod", "**": "pow", "&": "and", "|": "or", "^": "xor",
    "<<": "lshift", ">>": "rshift",
}


def compact_string_encoding(value):
    if value.isascii():
        return "a" + "".join(f"{ord(char):03d}" for char in value)
    return "u" + string_encoding(value)


REFLECTION_ATTRIBUTES = (
    "__code__", "__file__", "co_name", "co_qualname", "co_filename", "co_firstlineno",
    "co_argcount", "co_posonlyargcount", "co_kwonlyargcount", "co_flags", "co_varnames",
    "co_names", "co_freevars", "co_cellvars", "f_back", "f_code", "f_globals", "f_locals",
    "f_builtins", "f_lasti", "f_lineno", "gi_code", "gi_frame", "gi_running", "gi_suspended",
    "gi_yieldfrom", "tb_frame", "tb_lasti", "tb_lineno", "tb_next",
)


class ScratchRuntime:
    def __init__(self, program, *, keep_runtime_state=True):
        self.program = program
        self.keep_runtime_state = keep_runtime_state
        self.data = {}
        self.operations = {}
        self.input_characters = None
        input_symbol = program.symbols.get("input")
        loads_input = input_symbol is not None and any(
            op == "LOAD" and name == input_symbol and address == -1
            for op, name, address, _, _ in program.code
        )
        self.uses_input = program.stdin is None and (loads_input or "sys" in program.bundled_modules)
        self.uses_chr = "chr" in program.symbols
        constant_strings = {entry[1] for entry in program.constants if entry[0] == "str"}
        reflection_symbols = {program.symbols.get(name) for name in REFLECTION_ATTRIBUTES}
        self.reflect_all_regions = ("inspect" in program.module_ids
                                    or bool(constant_strings.intersection(REFLECTION_ATTRIBUTES))
                                    or any(op in ("GET_ATTR", "SET_ATTR", "DEL_ATTR") and arg in reflection_symbols
                                           for op, arg, _, _, _ in program.code))
        referenced = constant_strings | program.symbols.keys()
        self.uses_case = bool(referenced.intersection(CASE_METHODS))
        self.uses_text_masks = self.uses_case or bool(referenced.intersection((*TEXT_MASKS, *CASED_PREDICATES, "isidentifier")))
        self.stdin_constant = program.constant(program.stdin) if program.stdin is not None else 0
        self.init_symbols = {
            f"_sym_{local}": program.symbol(name)
            for local, name in {"init": "__init__", "name": "__name__", "package": "__package__", "sep": "sep",
                                "end": "end", "type": "type", "value": "value", "args": "args", "exit_code": "code",
                                "match_args": "__match_args__", "extend": "_extend_list",
                                "extend_return": "_extend_and_return", "getitem": "__getitem__",
                                "setitem": "__setitem__", "delitem": "__delitem__", "iter": "__iter__",
                                "len": "__len__", "bool": "__bool__", "contains": "__contains__", "next": "__next__",
                                "call": "__call__", "eq": "__eq__", "lt": "__lt__", "le": "__le__",
                                "gt": "__gt__", "ge": "__ge__", "ne": "__ne__", "add": "__add__",
                                "dict_init": "_dict_init", "collect_bytes": "_collect_bytes",
                                "bytes_ctor": "_bytes_text_ctor", "traceback_ctor": "_traceback_constructor",
                                "not_implemented": "NotImplemented",
                                "repr": "__repr__", "str": "__str__", "int": "__int__", "float": "__float__",
                                "repr_builtin": "repr",
                                "neg": "__neg__", "pos": "__pos__", "invert": "__invert__", "abs": "__abs__",
                                "print_advanced": "_print_advanced", "file": "file", "flush": "flush",
                                "class_name": "__name__", "qualname": "__qualname__", "module_attr": "__module__", "floor": "__floor__",
                                "ceil": "__ceil__", "trunc": "__trunc__", "annotations": "__annotations__",
                                "bases": "__bases__", "mro": "__mro__", "class_getitem": "__class_getitem__",
                                "generic_alias": "_GenericAlias", "type_union": "_type_union",
                                "origin": "__origin__", "orig_bases": "__orig_bases__",
                                "namedtuple_fields": "_fields", "namedtuple_defaults": "_field_defaults",
                                "namedtuple_class": "_namedtuple_class",
                                "slice_start": "start", "slice_stop": "stop", "slice_step": "step",
                                "list_slice_set": "_list_slice_set", "list_slice_delete": "_list_slice_delete",
                                "dict_inplace": "_dict_inplace_union",
                                "class_attr": "__class__", "descriptor_get": "__get__", "descriptor_set": "__set__",
                                "descriptor_delete": "__delete__", "descriptor_name": "__set_name__",
                                "descriptor_names": "_assign_descriptor_names", "init_subclass": "__init_subclass__",
                                "property_fget": "fget", "property_fset": "fset", "property_fdel": "fdel",
                                "property_doc": "__doc__", "format_python": "_format_python",
                                "percent_format": "_str_percent", "stdout": "stdout", "orig_stdout": "__stdout__",
                                "getattr_hook": "__getattr__", "getattr_resolve": "_resolve_getattr",
                                "setattr_hook": "__setattr__", "delattr_hook": "__delattr__",
                                "slots_guard": "_pyscratch_slots", "hash_hook": "__hash__",
                                "exception_str": "_exception_str", "exception_repr": "_exception_repr",
                                "traceback": "__traceback__", "cause": "__cause__", "context": "__context__",
                                "suppress_context": "__suppress_context__",
                                "func_attr": "__func__", "self_attr": "__self__",
                                "enum_kind": "_enum_kind", "enum_call": "_enum_call",
                                "enum_iter": "_enum_iter", "enum_len": "_enum_len",
                                "enum_contains": "_enum_contains", "enum_bool": "_enum_bool",
                                "enum_name": "_name_", "enum_value": "_value_", "factory_call": "_pyscratch_factory", "protocol_attrs": "_pyscratch_protocol_attrs", "protocol_marker": "_is_protocol"}.items()
        }
        self.init_symbols.update({
            f"_reflect_{name.strip('_')}": program.symbol(name)
            for name in REFLECTION_ATTRIBUTES
        })
        self.init_symbols["_sys_module_id"] = program.module_ids.get("sys", 0)
        self.init_symbols["_stdin_constant"] = self.stdin_constant
        self.init_symbols["_stdin_binary_constant"] = (
            program.constant(program.stdin.encode("utf-8")) if program.stdin is not None else 0
        )
        self.init_symbols.update({
            f"_text_{local}": program.constant(value)
            for local, value in {"none": "None", "true": "True", "false": "False", "empty": ""}.items()
        })

    def fill(self):
        program = self.program
        data = self.data
        self.operations = {op: index for index, op in enumerate(sorted({row[0] for row in program.code}), 1)}
        operand_pairs = {(0, 0): 0}
        opcode_span = len(self.operations) + 1
        self.init_symbols["_opcode_span"] = opcode_span
        data["code_op"] = [
            self.operations[op] + opcode_span * operand_pairs.setdefault((b, c), len(operand_pairs))
            for op, a, b, c, line in program.code
        ]
        data["code_a"] = [row[1] for row in program.code]
        data["code_b"] = [pair[0] for pair in operand_pairs]
        data["code_c"] = [pair[1] for pair in operand_pairs]
        line_starts, source_lines = [], []
        region_entries = {region.entry for region in program.regions}
        previous = None
        for index, row in enumerate(program.code, 1):
            line = row[4]
            if index in region_entries or (line and line != previous):
                line_starts.append(index)
                source_lines.append(line)
                previous = line
        data["code_line_starts"] = line_starts
        data["code_line"] = source_lines
        data["module_name_constants"] = [program.constant(name) for name, _ in program.module_regions]
        data["module_package_constants"] = [
            program.constant(name if name in program.module_packages else name.rpartition(".")[0])
            for name, _ in program.module_regions
        ]
        data["module_parents"] = [
            program.module_ids.get(name.rpartition(".")[0], 0) for name, _ in program.module_regions
        ]
        data["module_children"] = [program.symbol(name.rpartition(".")[2]) for name, _ in program.module_regions]
        data["module_files"] = [program.regions[region - 1].filename for _, region in program.module_regions]
        data["module_file_constants"] = [program.constant(value) for value in data["module_files"]]
        data["module_entries"] = [program.regions[region - 1].entry for _, region in program.module_regions]
        data["module_region_ids"] = [region for _, region in program.module_regions]
        embed_sources = "inspect" in program.module_ids
        data["module_sources"] = [program.constant(source) if embed_sources and source is not None else 0
                                  for source in program.module_sources]
        data["loaded_modules"] = [0] * len(program.module_regions)
        data["function_name_symbols"] = [program.symbol(region.name) if region.name else 0 for region in program.regions]
        data["region_parent"] = [region.parent_region for region in program.regions]
        data["region_is_function"] = [int(region.scope.kind == "function") for region in program.regions]
        data["region_module"] = [program.module_ids.get(region.module_name, 0) for region in program.regions]
        self.init_symbols["_qual_dot"] = program.constant(".")
        self.init_symbols["_qual_locals"] = program.constant(".<locals>.")
        self.init_symbols["_qual_builtins"] = program.constant("builtins")
        data["function_entries"] = [region.entry for region in program.regions]
        data["function_generator"] = [int(region.scope.bindings.generator) for region in program.regions]
        data["function_counts"] = [len(region.parameter_names) for region in program.regions]
        data["function_positional"] = [region.positional for region in program.regions]
        data["function_posonly"] = [region.positional_only for region in program.regions]
        data["function_offsets"] = []
        data["function_varargs"] = []
        data["function_varkw"] = []
        data["param_names"] = []
        data["param_defaults"] = []
        for region in program.regions:
            data["function_offsets"].append(len(data["param_names"]) + 1)
            data["function_varargs"].append(program.symbol(region.vararg) if region.vararg else 0)
            data["function_varkw"].append(program.symbol(region.varkw) if region.varkw else 0)
            data["param_names"].extend(program.symbol(name) for name in region.parameter_names)
            defaults = {param: len(region.defaults) - index for index, param in enumerate(region.defaults)}
            data["param_defaults"].extend(defaults.get(index, 0) for index in range(len(region.parameter_names)))
        self.fill_reflection()
        data["call_keywords"] = program.call_keywords
        data["exception_names"] = list(EXCEPTIONS)
        data["exception_symbols"] = [program.symbol(name) for name in EXCEPTIONS]
        data["exception_parents"] = [list(EXCEPTIONS).index(parent) + 1 if parent else 0 for parent in EXCEPTIONS.values()]
        natives = (*NATIVES, "input", "getattr", "hasattr", "setattr", "delattr", "_default_setattr", "_default_delattr", "callable", "chr", "ord",
                   "id", "_render_scalar", "_plain_instance", "_instance_fields", "_object_kind",
                   "_is_type", "_mark_namedtuple", "_structseq_new", "_structseq_tail", "_new_traceback", "_function_details",
                   "_split_whitespace", "_pack_bytes", "_native_stdout", "_raw_print", "_current_exception",
                   "_loaded_modules", "_function_metadata", "_source_metadata", "_closure_bindings", "_enum_allocate", "_enum_base")
        data["object_kind_names"] = ["code", "frame", "traceback", "none", "bool", "int", "float", "str", "bytes", "list", "tuple", "dict",
                                     "set", "range", "instance", "class", "exception_type", "module",
                                     "function", "method", "native", "native_method", "native_descriptor", "generator",
                                     "iterator", "view", "slice", "super", "property", "classmethod", "staticmethod"]
        data["object_kind_constants"] = [program.constant(name) for name in data["object_kind_names"]]
        data["native_names"] = list(natives)
        data["native_symbols"] = [program.symbol(name) for name in natives]
        data["native_type_names"] = list(BUILTIN_TYPES)
        data["native_type_symbols"] = [program.symbol(name) for name in BUILTIN_TYPES]
        data["native_method_keys"] = list(METHODS)
        data["native_method_values"] = list(METHODS.values())
        data["python_method_keys"] = list(PYTHON_METHODS)
        data["python_method_symbols"] = [program.symbol(name) for name in PYTHON_METHODS.values()]
        data["native_property_keys"] = list(NATIVE_PROPERTIES)
        data["native_property_values"] = list(NATIVE_PROPERTIES.values())
        for name in (*METHODS, *PYTHON_METHODS, *NATIVE_PROPERTIES):
            program.symbol(name.split(":", 1)[1].rsplit(".", 1)[-1])
        data["binary_protocol_ops"] = list(BINARY_PROTOCOLS)
        data["binary_left_symbols"] = [program.symbol(f"__{name}__") for name in BINARY_PROTOCOLS.values()]
        data["binary_right_symbols"] = [program.symbol(f"__r{name}__") for name in BINARY_PROTOCOLS.values()]
        data["binary_inplace_symbols"] = [program.symbol(f"__i{name}__") for name in BINARY_PROTOCOLS.values()]
        data["math_operations"] = ["math." + name for name in MATH_EXPORTS]
        if "unicodedata" in program.bundled_modules:
            data.update(unicode_property_data())
        if "stringprep" in program.bundled_modules:
            data.update(stringprep_data())
        if self.uses_text_masks:
            data["unicode_range_start"], data["unicode_range_mask"] = character_ranges()
        if self.uses_case:
            data.update(unicode_case_data())
        data["text_predicate_names"] = list(TEXT_MASKS)
        data["text_predicate_masks"] = list(TEXT_MASKS.values())
        if "html" in program.bundled_modules:
            from html.entities import html5

            data["html_entity_names"] = ["a" + "".join(f"{ord(char):03d}" for char in name) for name in html5]
            data["html_entity_text"] = list(html5.values())
            data["html_entity_codes"] = [string_encoding(value) for value in html5.values()]
        data["random_operations"] = list(NATIVE_EXPORTS["random"].values()) if "random" in program.bundled_modules else []
        if data["random_operations"]:
            data["mt_xor"] = [a ^ b for a in range(16) for b in range(16)]
            data["mt_and"] = [a & b for a in range(16) for b in range(16)]
        data["ascii_characters"] = ["".join(chr(code) if code != 8 else "?" for code in range(128))]
        whitespace = "".join(chr(code) for code in range(0x3001) if chr(code).isspace())
        data["whitespace_characters"] = [whitespace, string_encoding(whitespace)]
        self.init_symbols["_sym_object"] = program.symbol("object")
        self.init_symbols["_builtin_region"] = program.builtin_region
        self.init_symbols["_builtin_entry"] = program.regions[program.builtin_region - 1].entry
        data["collector_names"] = ["list", "tuple", "dict", "set"]
        data["collector_symbols"] = [
            program.symbol("_dict_from_iterable" if name == "dict" else "_collect_" + name)
            for name in data["collector_names"]
        ]
        data["symbol_names"] = list(program.symbols)
        data["symbol_codes"] = []
        data["symbol_code_data"] = [compact_string_encoding(name) for name in program.symbols]
        data["symbol_constants"] = [program.constant(name) for name in program.symbols]
        constants = [
            ("sym", program.symbols[row[1]], 0, row[3])
            if row[0] == "str" and row[1] in program.symbols
            else ("str", row[1], compact_string_encoding(row[1]), row[3])
            if row[0] == "str" else row
            for row in program.constants
        ]
        for index, name in enumerate(("const_kind", "const_a", "const_b", "const_c")):
            data[name] = [row[index] for row in constants]
        data["character_code"] = [string_encoding(char) for char in program.characters]
        data["character_text"] = list(program.characters)
        if self.uses_input:
            data["input_tables"], self.input_characters = input_alphabet()
            data["input_case_codes"] = [ord(char) for char in self.input_characters]
        elif self.uses_chr:
            data["input_tables"] = ["", "", utf16_units()]

    def fill_reflection(self):
        program = self.program
        data = self.data
        symbols = {index: name for name, index in program.symbols.items()}
        addresses = [region.entry - 1 for region in program.regions] + [len(program.code)]
        parents = {id(region.scope): index for index, region in enumerate(program.regions)}
        cells = [set() for region in program.regions]
        rows = []
        for index, region in enumerate(program.regions):
            bindings = {}
            attributes = {}
            locals_in_order = {}
            include_bindings = self.reflect_all_regions or not region.filename.startswith("<")
            instructions = program.code[addresses[index]:addresses[index + 1]] if include_bindings else ()
            for operation, name, depth, _, _ in instructions:
                if operation in {"LOAD", "STORE", "DELETE"} and not symbols[name].startswith("$"):
                    if depth == 0:
                        locals_in_order[name] = None
                    else:
                        bindings.setdefault(name, depth)
                        if depth > 0:
                            parent = region.scope
                            for _ in range(depth):
                                parent = parent.parent
                            cells[parents[id(parent)]].add(name)
                elif operation in {"GET_ATTR", "SET_ATTR", "DEL_ATTR", "IMPORT_MEMBER"}:
                    attributes[name] = None
            arguments = [program.symbol(name) for name in
                         (*region.parameter_names, region.vararg, region.varkw) if name]
            local_names = list(dict.fromkeys(arguments + list(locals_in_order)))
            free_names = sorted((name for name, depth in bindings.items() if depth > 0), key=symbols.get)
            names = list(dict.fromkeys([name for name, depth in bindings.items() if depth <= 0] + list(attributes)))
            rows.append((arguments, local_names, free_names, names, bindings, attributes))
        data["region_first_line"] = [region.first_line for region in program.regions]
        data["region_last_line"] = [region.last_line for region in program.regions]
        data["region_file_constants"] = [program.constant(region.filename) for region in program.regions]
        data["region_flags"] = [
            3 | (4 if region.vararg else 0) | (8 if region.varkw else 0)
            | (16 if region.scope.parent and region.scope.parent.kind == "function" else 0)
            | (32 if region.scope.bindings.generator else 0)
            if region.scope.kind == "function" else 0
            for region in program.regions
        ]
        for field in ("varnames", "freevars", "names", "cellvars", "bindings"):
            data[f"reflection_{field}_starts"] = []
            data[f"reflection_{field}_lengths"] = []
            data[f"reflection_{field}"] = []
        data["reflection_binding_depth"] = []
        for index, (arguments, local_names, free_names, names, bindings, attributes) in enumerate(rows):
            cell_names = [name for name in arguments if name in cells[index]]
            cell_names.extend(sorted(cells[index] - set(arguments), key=symbols.get))
            local_names = [name for name in local_names if name in arguments or name not in cells[index]]
            global_or_free = {name: depth for name, depth in bindings.items()}
            for name in attributes:
                global_or_free.setdefault(name, -3)
            for field, names_for_region in (
                ("varnames", local_names), ("freevars", free_names), ("names", names),
                ("cellvars", cell_names), ("bindings", list(global_or_free)),
            ):
                values = data[f"reflection_{field}"]
                data[f"reflection_{field}_starts"].append(len(values) + 1)
                data[f"reflection_{field}_lengths"].append(len(names_for_region))
                values.extend(names_for_region)
            data["reflection_binding_depth"].extend(global_or_free.values())

    def dispatch_lines(self, operations):
        if len(operations) == 1:
            return [f"_op_{operations[0].lower()}()"]
        half = len(operations) // 2
        return [f"if _operation < {self.operations[operations[half]]}:",
                *("    " + line for line in self.dispatch_lines(operations[:half])),
                "else:", *("    " + line for line in self.dispatch_lines(operations[half:]))]

    def link(self):
        self.fill()
        definitions = []
        names = ("vm_core", "vm_values", "vm_integers", "vm_calls", "vm_builtins",
                 "vm_dispatch", "vm_heap", "vm_input", "vm_protocols", "vm_sequences", "vm_number_parsing",
                 "vm_random", "vm_special_values", "vm_text", "vm_types", "vm_portable", "vm_descriptors", "vm_enum",
                 "vm_reflection", "vm_traceback")
        for name in names:
            source = (TEMPLATE_DIRECTORY / f"{name}.scratchpy").read_text(encoding="utf-8")
            definitions.extend(ast.parse(source, filename=name).body)
        dispatch = "def _dispatch():\n" + "\n".join("    " + line for line in self.dispatch_lines(list(self.operations)))
        definitions.extend(ast.parse(dispatch).body)
        definitions.extend(ast.parse(BOOTSTRAP).body)
        by_name = {definition.name: definition for definition in definitions}
        reachable = set()
        pending = ["_bootstrap", "_run_batch"]
        while pending:
            name = pending.pop()
            if name not in reachable:
                reachable.add(name)
                pending.extend(node.func.id for node in ast.walk(by_name[name])
                               if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in by_name)
        definitions = [definition for definition in definitions if definition.name in reachable]
        reset = set()
        for definition in definitions:
            reset.update(node.args[0].value for node in ast.walk(definition)
                         if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                         and node.func.id in {"_append", "_replace", "_pop", "_clear"})
        reset.difference_update({"loaded_modules", "symbol_codes", "symbol_names"})
        runtime_lists = sorted(reset)
        startup = [f"_clear({name!r})" for name in runtime_lists]
        startup += ["_clear('symbol_codes')",
                    f"while _length('symbol_names') > {len(self.data['symbol_names'])}:", "    _pop('symbol_names')"]
        startup.extend(f"{name} = {value}" for name, value in self.init_symbols.items())
        startup += [
            "_pi = 3141592653589793 / 1000000000000000",
            "_bootstrap()",
            "while _frame > 0:",
            "    _run_batch()",
            "    _wait(0)",
            "if _pending_output != '':",
            "    print(_pending_output)",
        ]
        if not self.keep_runtime_state:
            startup += [
                *(f"_clear({name!r})" for name in runtime_lists),
                "_clear('loaded_modules')",
                f"while _length('loaded_modules') < {len(self.data['loaded_modules'])}:",
                "    _append('loaded_modules', 0)",
            ]
            startup += ["_clear('symbol_codes')",
                        f"while _length('symbol_names') > {len(self.data['symbol_names'])}:", "    _pop('symbol_names')"]
            # Large temporary strings duplicate read-only tables if retained in saved projects.
            runtime_variables = {node.id for definition in definitions for node in ast.walk(definition)
                                 if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
            startup.extend(f"{name} = ''" for name in ("_unicode_codes", "_mt_packed", "_pending_output")
                           if name in runtime_variables)
        return definitions, ast.parse("\n".join(startup)).body


BOOTSTRAP = """
def _bootstrap():
    _frame = 0
    _line = 0
    _reason = ""
    _payload = 0
    _goal = 0
    _stack_free = 0
    _free_object = 0
    _free_entry = 0
    _free_frame = 0
    _free_handler = 0
    _gc_epoch = 0
    _gc_work = 0
    _gc_threshold = 2000
    _error_module = 0
    _equal_depth = 0
    _order_depth = 0
    _stdin_cursor = 0
    _stdin_mode = ""
    _recursion_limit = 1000
    _pending_output = ""
    _allocate("none", 0, 0, 0, 0)
    _allocate("bool", 0, 0, 0, 0)
    _allocate("bool", 1, 0, 0, 0)
    _allocate("not_implemented", 0, 0, 0, 0)
    _not_implemented = _result
    _boot_index = 1
    _restore_symbol_codes()
    while _boot_index <= _length("const_kind"):
        _boot_kind = _item("const_kind", _boot_index)
        if _boot_kind == "none":
            _result = 1
        elif _boot_kind == "bool":
            _result = 2 + _item("const_a", _boot_index)
        elif _boot_kind == "sym":
            _boot_symbol = _item("const_a", _boot_index)
            _allocate("str", _item("symbol_names", _boot_symbol), _item("symbol_codes", _boot_symbol), _item("const_c", _boot_index), 0)
        elif _boot_kind == "str":
            _expand_text_code(_item("const_b", _boot_index))
            _allocate("str", _item("const_a", _boot_index), _result, _item("const_c", _boot_index), 0)
        else:
            _allocate(_boot_kind, _item("const_a", _boot_index), _item("const_b", _boot_index), _item("const_c", _boot_index), 0)
        _append("constant_handles", _result)
        _boot_index = _boot_index + 1
    _allocate("env", 0, 0, 0, 0)
    _builtins = _result
    _raw_put(_builtins, _sym_not_implemented, _not_implemented)
    _allocate("class", 0, _sym_object, 0, 0)
    _object = _result
    _raw_put(_builtins, _sym_object, _object)
    _builtin_mro(_object, 0)
    _boot_index = 1
    while _boot_index <= _length("native_names"):
        _allocate("native", _item("native_names", _boot_index), 0, 0, 0)
        _raw_put(_builtins, _item("native_symbols", _boot_index), _result)
        _boot_index = _boot_index + 1
    _boot_index = 1
    while _boot_index <= _length("exception_names"):
        _boot_parent = _item("exception_types", _item("exception_parents", _boot_index)) + 0
        if _boot_parent == 0:
            _boot_parent = _object
        _allocate("exception_type", _boot_parent, _item("exception_symbols", _boot_index), 0, 0)
        _boot_exception_type = _result
        _append("exception_types", _result)
        _raw_put(_builtins, _item("exception_symbols", _boot_index), _result)
        _builtin_mro(_boot_exception_type, _boot_parent)
        _boot_index = _boot_index + 1
    _boot_index = 1
    while _boot_index <= _length("loaded_modules"):
        _replace("loaded_modules", _boot_index, 0)
        _boot_index = _boot_index + 1
    _new_frame(_builtins, _builtins, _builtin_entry, "bootstrap", 0, _builtin_region)
    _frame = _result
"""
