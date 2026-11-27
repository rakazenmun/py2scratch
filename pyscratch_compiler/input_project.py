"""Scratch-native input and exact decoding of its UTF-16 answer."""

import ast
from functools import lru_cache
from itertools import groupby
from pathlib import Path


INPUT_BROADCAST = "Python input"
INPUT_BROADCAST_ID = "python_input"
DECODER_TARGET_NAME = "Python input decoder"
DECODER_ASSET = b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1" viewBox="0 0 1 1"/>'
DECODER_REFERENCE = "py-character reference"
DECODER_PREFIX = "py-character "

# Scratch's browser can use newer Unicode casing data than the compiler's Python.
RECENT_LOWERCASE = {
    "\u1c89": "\u1c8a", "\ua7cb": "\u0264", "\ua7cc": "\ua7cd", "\ua7ce": "\ua7cf",
    "\ua7d2": "\ua7d3", "\ua7d4": "\ua7d5", "\ua7da": "\ua7db", "\ua7dc": "\u019b",
}


def case_key(character):
    return RECENT_LOWERCASE.get(character, character.lower()).encode("utf-16-be", "surrogatepass")


@lru_cache(maxsize=1)
def utf16_units():
    # Scratch's project parser removes backspace from saved strings.
    return "".join(chr(code) for code in range(65536) if code != 8)


@lru_cache(maxsize=1)
def input_alphabet():
    units = utf16_units()
    representatives = []
    mapping = []
    collisions = []
    for key, group in groupby(sorted(units, key=case_key), key=case_key):
        characters = tuple(group)
        representative = key.decode("utf-16-be", "surrogatepass")
        representatives.append(representative if representative in characters else characters[0])
        if len(characters) == 1:
            mapping.append(f"{ord(characters[0]):05d}")
        else:
            # The Scratch string comparison ignores case. Matching a costume name preserves it.
            collisions.extend(characters)
            mapping.append("99999")
    return ["".join(representatives), "".join(mapping), units], collisions


def decoder_code():
    directory = Path(__file__).resolve().parent
    decoder = ast.parse((directory / "input_decoder.scratchpy").read_text(encoding="utf-8")).body
    common = ast.parse((directory / "vm_input.scratchpy").read_text(encoding="utf-8")).body
    return [*decoder, next(definition for definition in common if definition.name == "_codepoint_text")]
