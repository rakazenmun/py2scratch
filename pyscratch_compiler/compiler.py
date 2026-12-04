import argparse
import ast
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path
from .input_project import (
    DECODER_ASSET, DECODER_PREFIX, DECODER_REFERENCE, DECODER_TARGET_NAME,
    INPUT_BROADCAST, INPUT_BROADCAST_ID, decoder_code,
)
from .python_bytecode import BytecodeCompiler, CompileError, read_source
from .scratch_runtime import ScratchRuntime


def compact_id(prefix, index):
    digits = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    encoded = ""
    while index:
        index, remainder = divmod(index, len(digits))
        encoded = digits[remainder] + encoded
    return prefix + (encoded or "0")


class Compiler:
    def __init__(self, source, path=None, *, native=False, stdin=None, presentation=False, files=None):
        self.source = source
        self.path = path
        self.native = native
        self.stdin = stdin
        self.files = files
        self.presentation = presentation
        self.blocks = {}
        self.variables = {}
        self.counter = 0
        self.output_id = "output_list"
        self.runtime_mode = False
        self.runtime_lists = {}
        self.list_contents = {}
        self.procedures = {}
        self.parameters = set()
        self.broadcasts = {}
        self.input_decoder = None

    def new_id(self):
        self.counter += 1
        return compact_id("p", self.counter)

    def error(self, node, message):
        raise CompileError(f"line {node.lineno}: {message}")

    def block(self, opcode, parent=None, *, inputs=None, fields=None, shadow=False, top_level=False):
        block_id = self.new_id()
        data = {
            "opcode": opcode,
            "next": None,
            "parent": parent,
            "inputs": inputs or {},
            "fields": fields or {},
            "shadow": shadow,
            "topLevel": top_level,
        }
        if top_level:
            data.update(x=40, y=40)
        self.blocks[block_id] = data
        return block_id

    def variable(self, name):
        if name not in self.variables:
            self.variables[name] = compact_id("v", len(self.variables) + 1)
        return self.variables[name]

    def storage_label(self, name, identifier):
        return identifier if self.presentation and self.runtime_mode else name

    def literal(self, value, kind=4):
        return [1, [kind, str(value)]]

    def list_fields(self, name):
        identifier = self.runtime_lists.setdefault(name, compact_id("l", len(self.runtime_lists) + 1))
        return {"LIST": [self.storage_label(name, identifier), identifier]}

    def expression(self, node, parent):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return self.literal(node.value)
        if self.runtime_mode and isinstance(node, ast.Constant) and isinstance(node.value, str):
            return self.literal(node.value, 10)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return self.expression(ast.copy_location(ast.BinOp(ast.Constant(0), ast.Sub(), node.operand), node), parent)
        if self.runtime_mode and isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            operation = node.func.id
            if operation == "_answer":
                return [2, self.block("sensing_answer", parent)]
            if operation in {"_timer", "_days_since_2000"}:
                return [2, self.block("sensing_timer" if operation == "_timer" else "sensing_dayssince2000", parent)]
            if operation == "_costume_index":
                return [2, self.block("looks_costumenumbername", parent, fields={"NUMBER_NAME": ["number", None]})]
            text_ops = {
                "_letter": ("operator_letter_of", ("LETTER", "STRING")),
                "_text_size": ("operator_length", ("STRING",)),
                "_text_contains": ("operator_contains", ("STRING1", "STRING2")),
                "_random_integer": ("operator_random", ("FROM", "TO")),
            }
            if operation in text_ops:
                opcode, inputs = text_ops[operation]
                block_id = self.block(opcode, parent)
                self.blocks[block_id]["inputs"] = {
                    name: self.expression(arg, block_id) for name, arg in zip(inputs, node.args)
                }
                return [2, block_id]
            if operation == "_math":
                block_id = self.block("operator_mathop", parent, fields={"OPERATOR": [node.args[0].value, None]})
                self.blocks[block_id]["inputs"]["NUM"] = self.expression(node.args[1], block_id)
                return [2, block_id]
            if operation == "_join":
                block_id = self.block("operator_join", parent)
                self.blocks[block_id]["inputs"] = {
                    f"STRING{i}": self.expression(arg, block_id) for i, arg in enumerate(node.args, 1)
                }
                return [2, block_id]
            if operation in {"_item", "_last", "_length", "_find"}:
                opcode = {"_length": "data_lengthoflist", "_find": "data_itemnumoflist"}.get(operation, "data_itemoflist")
                block_id = self.block(opcode, parent, fields=self.list_fields(node.args[0].value))
                if operation == "_find":
                    self.blocks[block_id]["inputs"]["ITEM"] = self.expression(node.args[1], block_id)
                elif operation != "_length":
                    self.blocks[block_id]["inputs"]["INDEX"] = self.literal("last", 10) if operation == "_last" else self.expression(node.args[1], block_id)
                return [2, block_id]
        if isinstance(node, ast.Name):
            if node.id in self.parameters:
                return [2, self.block("argument_reporter_string_number", parent, fields={"VALUE": [node.id, None]})]
            var_id = self.variable(node.id)
            return [3, [12, self.storage_label(node.id, var_id), var_id], [4, "0"]]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            block_id = self.block("operator_not", parent)
            self.blocks[block_id]["inputs"]["OPERAND"] = self.expression(node.operand, block_id)
            return [2, block_id]
        if isinstance(node, ast.BoolOp):
            block_id = self.block("operator_and" if isinstance(node.op, ast.And) else "operator_or", parent)
            tail = node.values[1] if len(node.values) == 2 else ast.BoolOp(node.op, node.values[1:])
            self.blocks[block_id]["inputs"] = {
                f"OPERAND{i}": self.expression(item, block_id)
                for i, item in enumerate((node.values[0], tail), 1)
            }
            return [2, block_id]
        if isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod):
            opcode = {
                ast.Add: "operator_add",
                ast.Sub: "operator_subtract",
                ast.Mult: "operator_multiply",
                ast.Div: "operator_divide",
                ast.Mod: "operator_mod",
            }[type(node.op)]
            block_id = self.block(opcode, parent)
            self.blocks[block_id]["inputs"] = {
                "NUM1": self.expression(node.left, block_id),
                "NUM2": self.expression(node.right, block_id),
            }
            return [2, block_id]
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            mapping = {ast.Eq: "operator_equals", ast.Lt: "operator_lt", ast.Gt: "operator_gt"}
            op = node.ops[0]
            if isinstance(op, ast.NotEq):
                left, right, opcode, negate = node.left, node.comparators[0], "operator_equals", True
            elif isinstance(op, ast.LtE):
                left, right, opcode = node.left, node.comparators[0], "operator_gt"
                negate = True
            elif isinstance(op, ast.GtE):
                left, right, opcode = node.left, node.comparators[0], "operator_lt"
                negate = True
            elif type(op) in mapping:
                left, right, opcode, negate = node.left, node.comparators[0], mapping[type(op)], False
            else:
                self.error(node, "unsupported comparison")
            comparison = self.block(opcode, parent)
            self.blocks[comparison]["inputs"] = {
                "OPERAND1": self.expression(left, comparison),
                "OPERAND2": self.expression(right, comparison),
            }
            if negate:
                negation = self.block("operator_not", parent, inputs={"OPERAND": [2, comparison]})
                self.blocks[comparison]["parent"] = negation
                return [2, negation]
            return [2, comparison]
        self.error(node, f"unsupported expression: {type(node).__name__}")

    def sequence(self, statements, parent):
        first = previous = None
        for statement in statements:
            block_id = self.statement(statement, parent)
            if previous:
                self.blocks[previous]["next"] = block_id
                self.blocks[block_id]["parent"] = previous
            else:
                first = block_id
            previous = block_id
        return first

    def statement(self, node, parent):
        if self.runtime_mode and isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            expression = ast.BinOp(ast.Name(node.target.id, ast.Load()), node.op, node.value)
            return self.statement(ast.copy_location(ast.Assign([node.target], expression), node), parent)
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            identifier = self.variable(name)
            block_id = self.block("data_setvariableto", parent, fields={"VARIABLE": [self.storage_label(name, identifier), identifier]})
            self.blocks[block_id]["inputs"]["VALUE"] = self.expression(node.value, block_id)
            return block_id
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if self.runtime_mode and isinstance(call.func, ast.Name):
                if call.func.id in self.procedures:
                    procedure = self.procedures[call.func.id]
                    block_id = self.block("procedures_call", parent)
                    self.blocks[block_id]["mutation"] = procedure["call"]
                    self.blocks[block_id]["inputs"] = {
                        key: self.expression(arg, block_id)
                        for key, arg in zip(procedure["ids"], call.args, strict=True)
                    }
                    return block_id
                if call.func.id == "_wait":
                    block_id = self.block("control_wait", parent)
                    self.blocks[block_id]["inputs"]["DURATION"] = self.expression(call.args[0], block_id)
                    return block_id
                if call.func.id in {"_ask", "_switch_costume"}:
                    opcode, key = ("sensing_askandwait", "QUESTION") if call.func.id == "_ask" else ("looks_switchcostumeto", "COSTUME")
                    block_id = self.block(opcode, parent)
                    self.blocks[block_id]["inputs"][key] = self.expression(call.args[0], block_id)
                    return block_id
                if call.func.id == "_broadcast_input":
                    self.broadcasts[INPUT_BROADCAST_ID] = INPUT_BROADCAST
                    return self.block("event_broadcastandwait", parent, inputs={
                        "BROADCAST_INPUT": [1, [11, INPUT_BROADCAST, INPUT_BROADCAST_ID]]
                    })
                commands = {"_append": "data_addtolist", "_pop": "data_deleteoflist", "_clear": "data_deletealloflist", "_replace": "data_replaceitemoflist"}
                if call.func.id in commands:
                    block_id = self.block(commands[call.func.id], parent, fields=self.list_fields(call.args[0].value))
                    inputs = self.blocks[block_id]["inputs"]
                    if call.func.id == "_pop":
                        inputs["INDEX"] = self.literal("last", 10)
                    if call.func.id == "_replace":
                        inputs["INDEX"] = self.expression(call.args[1], block_id)
                    if call.func.id in {"_append", "_replace"}:
                        inputs["ITEM"] = self.expression(call.args[-1], block_id)
                    return block_id
            if isinstance(call.func, ast.Name) and call.func.id == "print" and len(call.args) == 1 and not call.keywords:
                block_id = self.block("data_addtolist", parent, fields={"LIST": ["output", self.output_id]})
                self.blocks[block_id]["inputs"]["ITEM"] = self.expression(call.args[0], block_id)
                return block_id
        if isinstance(node, ast.If):
            block_id = self.block("control_if_else" if node.orelse else "control_if", parent)
            self.blocks[block_id]["inputs"]["CONDITION"] = self.expression(node.test, block_id)
            child = self.sequence(node.body, block_id)
            if child:
                self.blocks[block_id]["inputs"]["SUBSTACK"] = [2, child]
            if node.orelse:
                self.blocks[block_id]["inputs"]["SUBSTACK2"] = [2, self.sequence(node.orelse, block_id)]
            return block_id
        if isinstance(node, ast.While) and not node.orelse:
            block_id = self.block("control_repeat_until", parent)
            condition = self.expression(node.test, block_id)
            if condition[0] == 2 and self.blocks[condition[1]]["opcode"] == "operator_not":
                condition = self.blocks.pop(condition[1])["inputs"]["OPERAND"]
                self.blocks[condition[1]]["parent"] = block_id
            else:
                negation = self.block("operator_not", block_id, inputs={"OPERAND": condition})
                if condition[0] == 2:
                    self.blocks[condition[1]]["parent"] = negation
                condition = [2, negation]
            self.blocks[block_id]["inputs"]["CONDITION"] = condition
            child = self.sequence(node.body, block_id)
            if child:
                self.blocks[block_id]["inputs"]["SUBSTACK"] = [2, child]
            return block_id
        self.error(node, f"unsupported statement: {type(node).__name__}")

    def register_procedures(self, definitions):
        for layout, definition in enumerate(definitions):
            args = [arg.arg for arg in definition.args.args]
            ids = [f"arg{i}" for i in range(len(args))]
            display_name = definition.name.lstrip("_").replace("_", " ")
            proccode = display_name + " %s" * len(args)
            call = {"tagName": "mutation", "children": [], "proccode": proccode,
                    "argumentids": json.dumps(ids), "warp": "true"}
            root = self.block("procedures_definition", top_level=True)
            self.blocks[root].update(x=850 + (layout // 18) * 840, y=40 + (layout % 18) * 500)
            prototype = self.block("procedures_prototype", root, shadow=True)
            self.blocks[root]["inputs"]["custom_block"] = [1, prototype]
            self.blocks[prototype]["mutation"] = dict(call, argumentnames=json.dumps(args),
                                                      argumentdefaults=json.dumps([""] * len(args)))
            for key, name in zip(ids, args, strict=True):
                reporter = self.block("argument_reporter_string_number", prototype,
                                      fields={"VALUE": [name, None]}, shadow=True)
                self.blocks[prototype]["inputs"][key] = [1, reporter]
            self.procedures[definition.name] = {"root": root, "call": call, "ids": ids}
        for definition in definitions:
            self.parameters = {arg.arg for arg in definition.args.args}
            root = self.procedures[definition.name]["root"]
            self.blocks[root]["next"] = self.sequence(definition.body, root)
        self.parameters.clear()

    def compile(self):
        if self.native:
            if self.stdin is not None or self.files:
                raise CompileError("embedded files require the default runtime")
            statements = ast.parse(self.source).body
        else:
            self.runtime_mode = True
            program = BytecodeCompiler(self.source, self.path, stdin=self.stdin, files=self.files).compile()
            runtime = ScratchRuntime(program, keep_runtime_state=not self.presentation)
            definitions, statements = runtime.link()
            self.list_contents = runtime.data
            self.register_procedures(definitions)
            if runtime.input_characters is not None:
                self.input_decoder = self.make_input_decoder(runtime.input_characters)
        hat = self.block("event_whenflagclicked", top_level=True)
        clear = self.block("data_deletealloflist", hat, fields={"LIST": ["output", self.output_id]})
        self.blocks[hat]["next"] = clear
        first = self.sequence(statements, clear)
        self.blocks[clear]["next"] = first
        return self.project()

    def make_input_decoder(self, characters):
        compiler = Compiler("", presentation=self.presentation)
        compiler.runtime_mode = True
        compiler.counter = 1000000
        compiler.variables = self.variables
        compiler.runtime_lists = self.runtime_lists
        compiler.register_procedures(decoder_code())
        hat = compiler.block("event_whenbroadcastreceived", top_level=True, fields={
            "BROADCAST_OPTION": [INPUT_BROADCAST, INPUT_BROADCAST_ID]
        })
        body = ast.parse("_ask(_input_prompt)\n_answer_to_codepoints()").body
        compiler.blocks[hat]["next"] = compiler.sequence(body, hat)
        asset_id = hashlib.md5(DECODER_ASSET).hexdigest()
        costumes = [
            {"assetId": asset_id, "name": name, "md5ext": asset_id + ".svg",
             "dataFormat": "svg", "rotationCenterX": 0, "rotationCenterY": 0}
            for name in (DECODER_REFERENCE, *(DECODER_PREFIX + char for char in characters))
        ]
        decoder = {
            "isStage": False, "name": DECODER_TARGET_NAME, "variables": {}, "lists": {},
            "broadcasts": {}, "blocks": compiler.blocks, "comments": {}, "currentCostume": 0,
            "costumes": costumes, "sounds": [], "volume": 100, "layerOrder": 1,
            "visible": False, "x": 0, "y": 0, "size": 100, "direction": 90,
            "draggable": False, "rotationStyle": "all around",
        }
        return decoder, (asset_id + ".svg", DECODER_ASSET)

    def project(self):
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="480" height="360"><rect width="480" height="360" fill="#f3f5fa"/></svg>'
        asset_id = hashlib.md5(svg.encode()).hexdigest()
        stage = {
            "isStage": True, "name": "Stage",
            "variables": {identifier: [self.storage_label(name, identifier), 0] for name, identifier in self.variables.items()},
            "lists": {self.output_id: ["output", []], **{
                identifier: [self.storage_label(name, identifier), self.list_contents.get(name, [])]
                for name, identifier in self.runtime_lists.items()
            }},
            "broadcasts": self.broadcasts, "blocks": self.blocks, "comments": {},
            "currentCostume": 0,
            "costumes": [{"assetId": asset_id, "name": "backdrop1", "md5ext": asset_id + ".svg", "dataFormat": "svg", "rotationCenterX": 240, "rotationCenterY": 180}],
            "sounds": [], "volume": 100, "layerOrder": 0, "tempo": 60,
            "videoTransparency": 50, "videoState": "on",
        }
        targets = [stage]
        assets = {asset_id + ".svg": svg.encode()}
        if self.input_decoder is not None:
            decoder, (filename, contents) = self.input_decoder
            targets.append(decoder)
            assets[filename] = contents
        width, height = (460, 340) if self.presentation else (160, 200)
        return {"targets": targets, "monitors": [{"id": self.output_id, "mode": "list", "opcode": "data_listcontents", "params": {"LIST": "output"}, "spriteName": None, "value": [], "width": width, "height": height, "x": 8, "y": 8, "visible": True}], "extensions": [], "meta": {"semver": "3.0.0", "vm": "11.0.0", "agent": "python-scratch prototype"}}, assets


def compile_source(source, output, *, source_path=None, native=False, stdin=None, presentation=False, files=None):
    """Compile a source string and atomically write the generated project."""
    output = Path(output)
    project, assets = Compiler(source, source_path, native=native, stdin=stdin, presentation=presentation, files=files).compile()
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".py2scratch-", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("project.json", json.dumps(
                project, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
            ).encode("utf-8", errors="backslashreplace"))
            for filename, content in assets.items():
                archive.writestr(filename, content)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return output


def compile_file(source, output, *, native=False, stdin=None, presentation=False, files=None):
    """Compile a Python file, resolving imports relative to its directory."""
    source, output = Path(source), Path(output)
    if source.resolve() == output.resolve():
        raise CompileError("source and output must be different files")
    return compile_source(read_source(source), output, source_path=source, native=native, stdin=stdin,
                          presentation=presentation, files=files)


def main():
    parser = argparse.ArgumentParser(description="Compile Python source to an editable Scratch 3 project")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--native", action="store_true", help="emit direct blocks for the original numeric subset")
    parser.add_argument("--stdin-file", type=Path, help="embed UTF-8 test input for the generated Scratch project")
    parser.add_argument("--file", action="append", default=[], metavar="LOCAL[=VIRTUAL]",
                        help="embed a local file into the project virtual filesystem")
    parser.add_argument("--presentation", action="store_true", help="expand the output list and clear temporary data on exit")
    args = parser.parse_args()
    try:
        stdin = args.stdin_file.read_bytes().decode("utf-8") if args.stdin_file is not None else None
        files = {}
        for specification in args.file:
            local, separator, virtual = specification.partition("=")
            path = Path(local)
            files[virtual if separator else path.name] = path.read_bytes()
        compile_file(args.source, args.output, native=args.native, stdin=stdin, presentation=args.presentation, files=files)
    except (CompileError, SyntaxError, OSError, UnicodeError) as exc:
        parser.exit(1, f"{exc}\n")
    print(args.output)


if __name__ == "__main__":
    main()
