# API coverage

Reference implementation is cpython 3.12.16 on linux.

- Declared module-level names: **1440/1536 (93.8%)**.
- Declared class members: **1897/2022 (93.8%)**.
- Combined declared surface: **3337/3558 (93.8%)**.

This inventory counts declared names, including source declarations, imports, inherited members, constructor fields, named tuple fields, and registered runtime members. The reference uses public module exports and public class members. A declaration can still have behavioral limitations. Differential tests verify specific behavior in the Scratch VM.

| Module | Top-level names | Class members |
| --- | ---: | ---: |
| `argparse` | 18/18 | 61/61 |
| `array` | 3/3 | 38/40 |
| `base64` | 20/20 | 0/0 |
| `binascii` | 14/14 | 6/6 |
| `bisect` | 6/6 | 0/0 |
| `calendar` | 45/45 | 172/172 |
| `cmath` | 30/30 | 0/0 |
| `codecs` | 44/44 | 37/43 |
| `collections` | 9/9 | 136/136 |
| `colorsys` | 6/6 | 0/0 |
| `configparser` | 20/20 | 135/135 |
| `contextlib` | 10/14 | 5/13 |
| `copy` | 3/3 | 3/3 |
| `copyreg` | 5/5 | 0/0 |
| `csv` | 21/23 | 34/34 |
| `dataclasses` | 13/13 | 14/16 |
| `datetime` | 9/9 | 94/94 |
| `decimal` | 37/37 | 176/176 |
| `difflib` | 12/12 | 16/18 |
| `fnmatch` | 4/4 | 0/0 |
| `fractions` | 1/1 | 10/10 |
| `functools` | 14/14 | 4/4 |
| `getopt` | 4/4 | 10/10 |
| `graphlib` | 2/2 | 9/9 |
| `gzip` | 5/5 | 27/32 |
| `heapq` | 8/8 | 0/0 |
| `html` | 2/2 | 0/0 |
| `inspect` | 90/104 | 88/91 |
| `io` | 22/22 | 75/80 |
| `ipaddress` | 18/19 | 129/133 |
| `itertools` | 20/20 | 1/1 |
| `json` | 7/7 | 0/0 |
| `keyword` | 4/4 | 0/0 |
| `logging` | 45/45 | 127/127 |
| `math` | 61/61 | 0/0 |
| `ntpath` | 41/41 | 0/0 |
| `operator` | 55/55 | 0/0 |
| `pathlib` | 6/6 | 212/252 |
| `posixpath` | 41/41 | 0/0 |
| `pprint` | 7/7 | 4/5 |
| `queue` | 6/6 | 30/30 |
| `quopri` | 4/4 | 0/0 |
| `random` | 25/26 | 24/50 |
| `re` | 31/31 | 50/50 |
| `reprlib` | 3/3 | 11/12 |
| `shlex` | 4/4 | 8/8 |
| `stat` | 81/81 | 0/0 |
| `statistics` | 20/20 | 16/16 |
| `string` | 12/12 | 16/17 |
| `stringprep` | 19/28 | 0/0 |
| `struct` | 8/8 | 3/3 |
| `sys` | 47/77 | 0/0 |
| `textwrap` | 6/6 | 2/6 |
| `time` | 26/37 | 16/16 |
| `timeit` | 4/4 | 3/4 |
| `token` | 75/75 | 0/0 |
| `tokenize` | 80/80 | 8/8 |
| `types` | 23/32 | 3/3 |
| `typing` | 99/99 | 61/61 |
| `unicodedata` | 12/16 | 0/14 |
| `unittest` | 24/25 | 0/0 |
| `uuid` | 13/22 | 20/20 |
| `warnings` | 8/8 | 0/0 |
| `zlib` | 28/29 | 3/3 |

## Reference names not detected by this inventory

### array

- `ArrayType`: buffer_info.
- `array`: buffer_info.

### codecs

- `CodecInfo`: count, index.
- `StreamReader`: charbuffertype.
- `StreamReaderWriter`: encoding.
- `StreamRecoder`: data_encoding, file_encoding.

### contextlib

- Module names: `AbstractAsyncContextManager`, `AsyncExitStack`, `aclosing`, `asynccontextmanager`.
- `AsyncExitStack`: aclose, callback, enter_async_context, enter_context, pop_all, push, push_async_callback, push_async_exit.

### csv

- Module names: `__doc__`, `__version__`.

### dataclasses

- `FrozenInstanceError`: name, obj.

### difflib

- `Match`: count, index.

### gzip

- `BadGzipFile`: characters_written, errno, filename, filename2, strerror.

### inspect

- Module names: `AGEN_CLOSED`, `AGEN_CREATED`, `AGEN_RUNNING`, `AGEN_SUSPENDED`, `CORO_CLOSED`, `CORO_CREATED`, `CORO_RUNNING`, `CORO_SUSPENDED`, `ClassFoundException`, `getasyncgenlocals`, `getasyncgenstate`, `getcoroutinelocals`, `getcoroutinestate`, `markcoroutinefunction`.
- `ClassFoundException`: add_note, args, with_traceback.

### io

- `UnsupportedOperation`: characters_written, errno, filename, filename2, strerror.

### ipaddress

- Module names: `functools`.
- `IPv4Interface`: hostmask, ip.
- `IPv6Interface`: hostmask, ip.

### pathlib

- `WindowsPath`: absolute, chmod, cwd, exists, expanduser, glob, group, hardlink_to, home, is_block_device, is_char_device, is_dir, is_fifo, is_file, is_junction, is_mount, is_socket, is_symlink, iterdir, lchmod, lstat, mkdir, open, owner, read_bytes, read_text, readlink, rename, replace, resolve, rglob, rmdir, samefile, stat, symlink_to, touch, unlink, walk, write_bytes, write_text.

### pprint

- `PrettyPrinter`: format.

### random

- Module names: `SystemRandom`.
- `Random`: VERSION.
- `SystemRandom`: VERSION, betavariate, binomialvariate, choice, choices, expovariate, gammavariate, gauss, getrandbits, getstate, lognormvariate, normalvariate, paretovariate, randbytes, randint, random, randrange, sample, seed, setstate, shuffle, triangular, uniform, vonmisesvariate, weibullvariate.

### reprlib

- `Repr`: repr_frozenset.

### string

- `Template`: pattern.

### stringprep

- Module names: `b1_set`, `b3_exceptions`, `c22_specials`, `c6_set`, `c7_set`, `c8_set`, `c9_set`, `unicodedata`, `unicodedata_320`.

### sys

- Module names: `activate_stack_trampoline`, `addaudithook`, `audit`, `breakpointhook`, `builtin_module_names`, `call_tracing`, `copyright`, `deactivate_stack_trampoline`, `flags`, `get_asyncgen_hooks`, `get_coroutine_origin_tracking_depth`, `getallocatedblocks`, `getdlopenflags`, `getrefcount`, `getsizeof`, `getswitchinterval`, `getunicodeinternedsize`, `hash_info`, `int_info`, `is_stack_trampoline_active`, `monitoring`, `set_asyncgen_hooks`, `set_coroutine_origin_tracking_depth`, `setdlopenflags`, `setprofile`, `setswitchinterval`, `settrace`, `stdlib_module_names`, `thread_info`, `unraisablehook`.

### textwrap

- `TextWrapper`: sentence_end_re, unicode_whitespace_trans, wordsep_re, wordsep_simple_re.

### time

- Module names: `CLOCK_BOOTTIME`, `CLOCK_MONOTONIC_RAW`, `CLOCK_PROCESS_CPUTIME_ID`, `CLOCK_THREAD_CPUTIME_ID`, `clock_settime`, `clock_settime_ns`, `process_time`, `process_time_ns`, `pthread_getcpuclockid`, `thread_time`, `thread_time_ns`.

### timeit

- `Timer`: print_exc.

### types

- Module names: `AsyncGeneratorType`, `CellType`, `ClassMethodDescriptorType`, `CoroutineType`, `GetSetDescriptorType`, `MemberDescriptorType`, `MethodWrapperType`, `WrapperDescriptorType`, `coroutine`.

### unicodedata

- Module names: `UCD`, `lookup`, `name`, `ucd_3_2_0`.
- `UCD`: bidirectional, category, combining, decimal, decomposition, digit, east_asian_width, is_normalized, lookup, mirrored, name, normalize, numeric, unidata_version.

### unittest

- Module names: `IsolatedAsyncioTestCase`.

### uuid

- Module names: `bytes_`, `getnode`, `int_`, `main`, `os`, `platform`, `sys`, `uuid1`, `uuid4`.

### zlib

- Module names: `DEF_BUF_SIZE`.

## v0.7.4 checkpoint

Both counts use the same 64 modules and 3,558 CPython 3.12.16 reference names.

| Release | Earlier counting rules | Current counting rules |
| --- | ---: | ---: |
| v0.7.3 | 3,050 (85.7%) | 3,293 (92.6%) |
| v0.7.4 | 3,061 (86.0%) | 3,337 (93.8%) |

The current inventory finds 243 existing names that the earlier count missed. With the same current rules applied to both releases, v0.7.4 adds 44 names. Run `python api_inventory.py --legacy` to reproduce the earlier counting rules.

- Tracebacks expose the frame, source line, instruction offset, and next traceback. `sys.exc_info()`, `inspect.trace()`, and context managers receive tracebacks. The VM instruction offsets differ from CPython bytecode offsets. Source text is available for user code compiled with `inspect`.
- Integer methods support signed byte conversion in both byte orders, arbitrary-width values, and the inherited numeric API on integer enums.
- Regex scanners preserve position across `match()` and `search()` calls. Regex subjects and patterns use the existing string-based engine.
- `uuid.uuid3()` and `uuid.uuid5()` accept UTF-8 text or bytes. `UUID` values are immutable and expose `is_safe`.

Run `python split_showcase.py` to generate 20 showcase parts covering all 64 modules. The verification suite checks output against CPython and checks that each part's saved project JSON fits under 5 MB.
