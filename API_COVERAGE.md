# API coverage

Reference implementation is cpython 3.12.16 on linux.

- Declared module-level names: **1433/1536 (93.3%)**.
- Declared class members: **1617/2022 (80.0%)**.
- Combined declared surface: **3050/3558 (85.7%)**.

This static inventory tracks declared or imported names (including stubs), not runtime compatibility. It excludes wildcard imports, constructor attributes, imported base classes, and dynamic factories. Actual behavior is tested separately using differential Scratch VM tests.

| Module | Top-level names | Class members |
| --- | ---: | ---: |
| `argparse` | 18/18 | 55/61 |
| `array` | 3/3 | 38/40 |
| `base64` | 20/20 | 0/0 |
| `binascii` | 14/14 | 0/6 |
| `bisect` | 6/6 | 0/0 |
| `calendar` | 45/45 | 144/172 |
| `cmath` | 30/30 | 0/0 |
| `codecs` | 44/44 | 37/43 |
| `collections` | 9/9 | 135/136 |
| `colorsys` | 6/6 | 0/0 |
| `configparser` | 20/20 | 105/135 |
| `contextlib` | 10/14 | 5/13 |
| `copy` | 3/3 | 0/3 |
| `copyreg` | 5/5 | 0/0 |
| `csv` | 21/23 | 34/34 |
| `dataclasses` | 13/13 | 0/16 |
| `datetime` | 9/9 | 79/94 |
| `decimal` | 37/37 | 125/176 |
| `difflib` | 12/12 | 13/18 |
| `fnmatch` | 4/4 | 0/0 |
| `fractions` | 1/1 | 8/10 |
| `functools` | 14/14 | 1/4 |
| `getopt` | 4/4 | 0/10 |
| `graphlib` | 2/2 | 6/9 |
| `gzip` | 5/5 | 15/32 |
| `heapq` | 8/8 | 0/0 |
| `html` | 2/2 | 0/0 |
| `inspect` | 88/104 | 74/91 |
| `io` | 22/22 | 72/80 |
| `ipaddress` | 18/19 | 115/133 |
| `itertools` | 20/20 | 0/1 |
| `json` | 7/7 | 0/0 |
| `keyword` | 4/4 | 0/0 |
| `logging` | 45/45 | 125/127 |
| `math` | 61/61 | 0/0 |
| `ntpath` | 41/41 | 0/0 |
| `operator` | 55/55 | 0/0 |
| `pathlib` | 6/6 | 212/252 |
| `posixpath` | 41/41 | 0/0 |
| `pprint` | 7/7 | 4/5 |
| `queue` | 6/6 | 27/30 |
| `quopri` | 4/4 | 0/0 |
| `random` | 25/26 | 24/50 |
| `re` | 31/31 | 24/50 |
| `reprlib` | 3/3 | 11/12 |
| `shlex` | 4/4 | 8/8 |
| `stat` | 81/81 | 0/0 |
| `statistics` | 20/20 | 13/16 |
| `string` | 12/12 | 8/17 |
| `stringprep` | 19/28 | 0/0 |
| `struct` | 8/8 | 0/3 |
| `sys` | 47/77 | 0/0 |
| `textwrap` | 6/6 | 2/6 |
| `time` | 26/37 | 16/16 |
| `timeit` | 4/4 | 3/4 |
| `token` | 75/75 | 0/0 |
| `tokenize` | 80/80 | 0/8 |
| `types` | 22/32 | 3/3 |
| `typing` | 99/99 | 61/61 |
| `unicodedata` | 12/16 | 0/14 |
| `unittest` | 24/25 | 0/0 |
| `uuid` | 9/22 | 15/20 |
| `warnings` | 8/8 | 0/0 |
| `zlib` | 28/29 | 0/3 |

## Reference names not detected by this inventory

### argparse

- `ArgumentError`: add_note, args, with_traceback.
- `ArgumentTypeError`: add_note, args, with_traceback.

### array

- `ArrayType`: buffer_info.
- `array`: buffer_info.

### binascii

- `Error`: add_note, args, with_traceback.
- `Incomplete`: add_note, args, with_traceback.

### calendar

- `IllegalMonthError`: add_note, args, with_traceback.
- `IllegalWeekdayError`: add_note, args, with_traceback.
- `Day`: as_integer_ratio, bit_count, bit_length, conjugate, denominator, from_bytes, imag, is_integer, numerator, real, to_bytes.
- `Month`: as_integer_ratio, bit_count, bit_length, conjugate, denominator, from_bytes, imag, is_integer, numerator, real, to_bytes.

### codecs

- `CodecInfo`: count, index.
- `StreamReader`: charbuffertype.
- `StreamReaderWriter`: encoding.
- `StreamRecoder`: data_encoding, file_encoding.

### collections

- `defaultdict`: default_factory.

### configparser

- `NoSectionError`: add_note, args, with_traceback.
- `DuplicateOptionError`: add_note, args, with_traceback.
- `DuplicateSectionError`: add_note, args, with_traceback.
- `NoOptionError`: add_note, args, with_traceback.
- `InterpolationError`: add_note, args, with_traceback.
- `InterpolationDepthError`: add_note, args, with_traceback.
- `InterpolationMissingOptionError`: add_note, args, with_traceback.
- `InterpolationSyntaxError`: add_note, args, with_traceback.
- `ParsingError`: add_note, args, with_traceback.
- `MissingSectionHeaderError`: add_note, args, with_traceback.

### contextlib

- Module names: `AbstractAsyncContextManager`, `AsyncExitStack`, `aclosing`, `asynccontextmanager`.
- `AsyncExitStack`: aclose, callback, enter_async_context, enter_context, pop_all, push, push_async_callback, push_async_exit.

### copy

- `Error`: add_note, args, with_traceback.

### csv

- Module names: `__doc__`, `__version__`.

### dataclasses

- `Field`: compare, default, default_factory, hash, init, kw_only, metadata, name, repr, type.
- `FrozenInstanceError`: add_note, args, name, obj, with_traceback.
- `InitVar`: type.

### datetime

- `date`: max, min, resolution.
- `datetime`: max, min, resolution.
- `time`: max, min, resolution.
- `timedelta`: max, min, resolution.
- `timezone`: max, min, utc.

### decimal

- `Clamped`: add_note, args, with_traceback.
- `Context`: Emax, Emin, capitals, clamp, prec, rounding.
- `ConversionSyntax`: add_note, args, with_traceback.
- `DecimalException`: add_note, args, with_traceback.
- `DecimalTuple`: digits, exponent, sign.
- `DivisionByZero`: add_note, args, with_traceback.
- `DivisionImpossible`: add_note, args, with_traceback.
- `DivisionUndefined`: add_note, args, with_traceback.
- `FloatOperation`: add_note, args, with_traceback.
- `Inexact`: add_note, args, with_traceback.
- `InvalidContext`: add_note, args, with_traceback.
- `InvalidOperation`: add_note, args, with_traceback.
- `Overflow`: add_note, args, with_traceback.
- `Rounded`: add_note, args, with_traceback.
- `Subnormal`: add_note, args, with_traceback.
- `Underflow`: add_note, args, with_traceback.

### difflib

- `Match`: a, b, count, index, size.

### fractions

- `Fraction`: denominator, numerator.

### functools

- `partial`: args, func, keywords.

### getopt

- `GetoptError`: add_note, args, msg, opt, with_traceback.
- `error`: add_note, args, msg, opt, with_traceback.

### graphlib

- `CycleError`: add_note, args, with_traceback.

### gzip

- `BadGzipFile`: add_note, args, characters_written, errno, filename, filename2, strerror, with_traceback.
- `GzipFile`: detach, isatty, mtime, myfileobj, readinto, readinto1, readlines, truncate, writelines.

### inspect

- Module names: `AGEN_CLOSED`, `AGEN_CREATED`, `AGEN_RUNNING`, `AGEN_SUSPENDED`, `CORO_CLOSED`, `CORO_CREATED`, `CORO_RUNNING`, `CORO_SUSPENDED`, `ClassFoundException`, `getasyncgenlocals`, `getasyncgenstate`, `getcoroutinelocals`, `getcoroutinestate`, `getinnerframes`, `markcoroutinefunction`, `trace`.
- `BufferFlags`: as_integer_ratio, bit_count, bit_length, conjugate, denominator, from_bytes, imag, is_integer, numerator, real, to_bytes.
- `ClassFoundException`: add_note, args, with_traceback.
- `EndOfBlock`: add_note, args, with_traceback.

### io

- `UnsupportedOperation`: add_note, args, characters_written, errno, filename, filename2, strerror, with_traceback.

### ipaddress

- Module names: `functools`.
- `AddressValueError`: add_note, args, with_traceback.
- `IPv4Interface`: hostmask, ip.
- `IPv4Network`: broadcast_address, hostmask, num_addresses, prefixlen.
- `IPv6Interface`: hostmask, ip.
- `IPv6Network`: broadcast_address, hostmask, num_addresses, prefixlen.
- `NetmaskValueError`: add_note, args, with_traceback.

### itertools

- `chain`: from_iterable.

### logging

- `Logger`: manager, root.

### pathlib

- `WindowsPath`: absolute, chmod, cwd, exists, expanduser, glob, group, hardlink_to, home, is_block_device, is_char_device, is_dir, is_fifo, is_file, is_junction, is_mount, is_socket, is_symlink, iterdir, lchmod, lstat, mkdir, open, owner, read_bytes, read_text, readlink, rename, replace, resolve, rglob, rmdir, samefile, stat, symlink_to, touch, unlink, walk, write_bytes, write_text.

### pprint

- `PrettyPrinter`: format.

### queue

- `Full`: add_note, args, with_traceback.

### random

- Module names: `SystemRandom`.
- `Random`: VERSION.
- `SystemRandom`: VERSION, betavariate, binomialvariate, choice, choices, expovariate, gammavariate, gauss, getrandbits, getstate, lognormvariate, normalvariate, paretovariate, randbytes, randint, random, randrange, sample, seed, setstate, shuffle, triangular, uniform, vonmisesvariate, weibullvariate.

### re

- `error`: add_note, args, with_traceback.
- `Pattern`: flags, groupindex, groups, pattern, scanner.
- `Match`: endpos, lastgroup, lastindex, pos, re, regs, string.
- `RegexFlag`: as_integer_ratio, bit_count, bit_length, conjugate, denominator, from_bytes, imag, is_integer, numerator, real, to_bytes.

### reprlib

- `Repr`: repr_frozenset.

### statistics

- `StatisticsError`: add_note, args, with_traceback.

### string

- `Formatter`: check_unused_args, convert_field, format, format_field, get_field, get_value, parse, vformat.
- `Template`: pattern.

### stringprep

- Module names: `b1_set`, `b3_exceptions`, `c22_specials`, `c6_set`, `c7_set`, `c8_set`, `c9_set`, `unicodedata`, `unicodedata_320`.

### struct

- `error`: add_note, args, with_traceback.

### sys

- Module names: `activate_stack_trampoline`, `addaudithook`, `audit`, `breakpointhook`, `builtin_module_names`, `call_tracing`, `copyright`, `deactivate_stack_trampoline`, `flags`, `get_asyncgen_hooks`, `get_coroutine_origin_tracking_depth`, `getallocatedblocks`, `getdlopenflags`, `getrefcount`, `getsizeof`, `getswitchinterval`, `getunicodeinternedsize`, `hash_info`, `int_info`, `is_stack_trampoline_active`, `monitoring`, `set_asyncgen_hooks`, `set_coroutine_origin_tracking_depth`, `setdlopenflags`, `setprofile`, `setswitchinterval`, `settrace`, `stdlib_module_names`, `thread_info`, `unraisablehook`.

### textwrap

- `TextWrapper`: sentence_end_re, unicode_whitespace_trans, wordsep_re, wordsep_simple_re.

### time

- Module names: `CLOCK_BOOTTIME`, `CLOCK_MONOTONIC_RAW`, `CLOCK_PROCESS_CPUTIME_ID`, `CLOCK_THREAD_CPUTIME_ID`, `clock_settime`, `clock_settime_ns`, `process_time`, `process_time_ns`, `pthread_getcpuclockid`, `thread_time`, `thread_time_ns`.

### timeit

- `Timer`: print_exc.

### tokenize

- `TokenInfo`: count, end, exact_type, index, line, start, string, type.

### types

- Module names: `AsyncGeneratorType`, `CellType`, `ClassMethodDescriptorType`, `CoroutineType`, `GetSetDescriptorType`, `MemberDescriptorType`, `MethodWrapperType`, `TracebackType`, `WrapperDescriptorType`, `coroutine`.

### unicodedata

- Module names: `UCD`, `lookup`, `name`, `ucd_3_2_0`.
- `UCD`: bidirectional, category, combining, decimal, decomposition, digit, east_asian_width, is_normalized, lookup, mirrored, name, normalize, numeric, unidata_version.

### unittest

- Module names: `IsolatedAsyncioTestCase`.

### uuid

- Module names: `Enum`, `SafeUUID`, `bytes_`, `getnode`, `int_`, `main`, `os`, `platform`, `sys`, `uuid1`, `uuid3`, `uuid4`, `uuid5`.
- `SafeUUID`: safe, unknown, unsafe.
- `UUID`: int, is_safe.

### zlib

- Module names: `DEF_BUF_SIZE`.
- `error`: add_note, args, with_traceback.

## v0.7.3 checkpoint

On the same CPython 3.12.16 reference, v0.7.2 declares 2,753 of 3,558 APIs (77.4%). This update declares 3,050 (85.7%). The increase includes 75 tokenizer re-exports that the previous wildcard import already provided.

- **Reflection** includes compiled user source and source lines, function signatures, closure bindings, code metadata, live frames, stack inspection, and generator state and locals. Frame namespace dictionaries are snapshots. Scratch instruction offsets differ from CPython bytecode offsets. Source for bundled modules and CPython traceback objects remain unavailable.
- **Tokenization** emits Python 3.12 f-string tokens for nested expressions, format specifications, escaped braces, multiline strings, and named Unicode escapes. The tests compare token spans and untokenized output.
- **Mappings** support config parser and section-proxy mutations, converter registration and removal, and collection ordering rules. The DEFAULT section survives parser clearing.
- **Time** exposes the nine sequence fields and the two timezone attributes of `time.struct_time`, plus `date.timetuple()`. The virtual local timezone is UTC.
- **Typed I/O** exposes `IO[T]`, `BinaryIO`, and `TextIO` as annotated interfaces and supports generic I/O bases. Runtime streams still come from `io`.

The 64-module showcase can be split with `python split_showcase.py`. The verification suite checks that each part's saved project JSON fits under 5 MB.
