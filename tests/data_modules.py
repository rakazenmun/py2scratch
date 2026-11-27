import math
import json
import base64
import binascii
import io

text = "Café🙂\n漢字"
for encoding in ("UTF-8", "utf-8-sig", "utf-16", "utf-16-le", "UTF_16_BE"):
    payload = text.encode(encoding)
    assert bytes(text, encoding) == payload
    print(encoding, payload.hex(), payload.decode(encoding))
assert b"\xe1\x80A\xed\xa0\x80".decode("utf-8", "replace") == "�A���"
assert "aé🙂".encode("ascii", "replace") == b"a??"
assert bytes.fromhex("00 A1\n6d FF").hex("-", 2) == "00a1-6dff"

value = {"z": [123, -2.5, 0, True, None, {}], "text": text + chr(127), "empty": []}
serialized = json.dumps(value, sort_keys=True)
assert json.loads(serialized) == value
print(serialized)
print(json.dumps(value, indent=1, ensure_ascii=False))
assert json.loads(b'\xef\xbb\xbf{"x": "ok"}') == {"x": "ok"}
assert json.loads('{"x": "🙂"}'.encode("utf-16"))["x"] == "🙂"
assert json.loads('[1,1.5]', parse_int=lambda s: "i"+s, parse_float=lambda s: "f"+s) == ["i1","f1.5"]
assert json.loads('{"a":1,"a":2}', object_pairs_hook=lambda pairs: pairs) == [("a",1),("a",2)]
assert json.JSONDecoder().raw_decode("!{}[]", 1) == ({}, 3)
assert json.loads("[Infinity, -Infinity]") == [math.inf, -math.inf]
assert json.dumps([math.inf, -math.inf, math.nan]) == "[Infinity, -Infinity, NaN]"
try:
    json.loads('{\n"x": 1,}')
except json.JSONDecodeError as error:
    print(error.pos, error.lineno, error.colno)

with io.StringIO() as f:
    json.dump(value, f, ensure_ascii=False)
    assert f.tell() == len(f.getvalue())
    f.seek(0)
    assert json.load(f) == value
assert f.closed
with io.BytesIO(b"abc\nxyz") as file:
    assert file.readline() == b"abc\n"
    assert file.seek(-1, io.SEEK_END) == 6
    file.write(b"W")
    file.seek(9)
    file.write(b"Q")
    print(file.getvalue())
assert f.closed

data = b"\x01\xfe\xffdogs"
print(base64.b64encode(data), base64.urlsafe_b64encode(data), base64.b32encode(data), base64.b16encode(data))
assert base64.urlsafe_b64decode(base64.urlsafe_b64encode(data)) == data
assert base64.b32decode(base64.b32encode(data)) == data
assert base64.b32hexdecode(base64.b32hexencode(data)) == data
assert base64.decodebytes(base64.encodebytes(data)) == data
assert base64.b16decode(base64.b16encode(data)) == data
print(binascii.hexlify(data, b":", 3), binascii.crc32(data), binascii.crc_hqx(data, 0x4321))
try:
    base64.b64decode("YW#Jj", validate=True)
except binascii.Error:
    print("invalid base64")
