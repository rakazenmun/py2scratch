# API coverage

- Declared module-level names: **1311/1535 (85.4%)**.
- Declared class members: **1442/2022 (71.3%)**.
- Combined declared surface: **2753/3557 (77.4%)**.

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
| `collections` | 9/9 | 127/136 |
| `colorsys` | 6/6 | 0/0 |
| `configparser` | 20/20 | 74/135 |
| `contextlib` | 10/14 | 5/13 |
| `copy` | 3/3 | 0/3 |
| `copyreg` | 5/5 | 0/0 |
| `csv` | 21/23 | 34/34 |
| `dataclasses` | 13/13 | 0/16 |
| `datetime` | 9/9 | 78/94 |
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
| `inspect` | 44/104 | 14/91 |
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
| `stringprep` | 19/27 | 0/0 |
| `struct` | 8/8 | 0/3 |
| `sys` | 47/77 | 0/0 |
| `textwrap` | 6/6 | 2/6 |
| `time` | 26/37 | 0/16 |
| `timeit` | 4/4 | 3/4 |
| `token` | 75/75 | 0/0 |
| `tokenize` | 5/80 | 0/8 |
| `types` | 19/32 | 3/3 |
| `typing` | 99/99 | 2/61 |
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

- `Counter`: fromkeys, popitem.
- `OrderedDict`: fromkeys.
- `UserDict`: fromkeys, popitem.
- `defaultdict`: default_factory, fromkeys, popitem.
- `deque`: maxlen.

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
- `ConfigParser`: NONSPACECRE, OPTCRE, OPTCRE_NV, SECTCRE, clear, pop, popitem, setdefault, update.
- `RawConfigParser`: NONSPACECRE, OPTCRE, OPTCRE_NV, SECTCRE, clear, pop, popitem, setdefault, update.
- `SectionProxy`: clear, name, parser, pop, popitem, setdefault, update.
- `ConverterMapping`: GETTERCRE, clear, get, pop, popitem, setdefault.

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

- `date`: max, min, resolution, timetuple.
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

- Module names: `AGEN_CLOSED`, `AGEN_CREATED`, `AGEN_RUNNING`, `AGEN_SUSPENDED`, `Arguments`, `Attribute`, `BlockFinder`, `BufferFlags`, `CORO_CLOSED`, `CORO_CREATED`, `CORO_RUNNING`, `CORO_SUSPENDED`, `CO_ASYNC_GENERATOR`, `CO_COROUTINE`, `CO_GENERATOR`, `CO_ITERABLE_COROUTINE`, `CO_NESTED`, `CO_NEWLOCALS`, `CO_NOFREE`, `CO_OPTIMIZED`, `CO_VARARGS`, `CO_VARKEYWORDS`, `ClassFoundException`, `ClosureVars`, `EndOfBlock`, `FrameInfo`, `GEN_CLOSED`, `GEN_CREATED`, `GEN_RUNNING`, `GEN_SUSPENDED`, `TPFLAGS_IS_ABSTRACT`, `Traceback`, `classify_class_attrs`, `currentframe`, `findsource`, `formatannotationrelativeto`, `formatargvalues`, `getabsfile`, `getargs`, `getargvalues`, `getasyncgenlocals`, `getasyncgenstate`, `getblock`, `getclosurevars`, `getcomments`, `getcoroutinelocals`, `getcoroutinestate`, `getframeinfo`, `getgeneratorlocals`, `getgeneratorstate`, `getinnerframes`, `getlineno`, `getouterframes`, `getsource`, `getsourcelines`, `indentsize`, `markcoroutinefunction`, `stack`, `trace`, `walktree`.
- `ArgInfo`: args, count, index, keywords, locals, varargs.
- `Arguments`: args, count, index, varargs, varkw.
- `Attribute`: count, defining_class, index, kind, name, object.
- `BlockFinder`: tokeneater.
- `BoundArguments`: arguments, signature.
- `BufferFlags`: FORMAT, ND, READ, WRITABLE, WRITE, as_integer_ratio, bit_count, bit_length, conjugate, denominator, from_bytes, imag, is_integer, numerator, real, to_bytes.
- `ClassFoundException`: add_note, args, with_traceback.
- `ClosureVars`: builtins, count, globals, index, nonlocals, unbound.
- `EndOfBlock`: add_note, args, with_traceback.
- `FrameInfo`: code_context, count, filename, frame, function, index, lineno.
- `FullArgSpec`: annotations, args, count, defaults, index, kwonlyargs, kwonlydefaults, varargs, varkw.
- `Parameter`: annotation, default, kind, name.
- `Signature`: from_callable, parameters, return_annotation.
- `Traceback`: code_context, count, filename, function, index, lineno.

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

- Module names: `b1_set`, `b3_exceptions`, `c22_specials`, `c6_set`, `c7_set`, `c8_set`, `c9_set`, `unicodedata`.

### struct

- `error`: add_note, args, with_traceback.

### sys

- Module names: `activate_stack_trampoline`, `addaudithook`, `audit`, `breakpointhook`, `builtin_module_names`, `call_tracing`, `copyright`, `deactivate_stack_trampoline`, `flags`, `get_asyncgen_hooks`, `get_coroutine_origin_tracking_depth`, `getallocatedblocks`, `getdlopenflags`, `getrefcount`, `getsizeof`, `getswitchinterval`, `getunicodeinternedsize`, `hash_info`, `int_info`, `is_stack_trampoline_active`, `monitoring`, `set_asyncgen_hooks`, `set_coroutine_origin_tracking_depth`, `setdlopenflags`, `setprofile`, `setswitchinterval`, `settrace`, `stdlib_module_names`, `thread_info`, `unraisablehook`.

### textwrap

- `TextWrapper`: sentence_end_re, unicode_whitespace_trans, wordsep_re, wordsep_simple_re.

### time

- Module names: `CLOCK_BOOTTIME`, `CLOCK_MONOTONIC_RAW`, `CLOCK_PROCESS_CPUTIME_ID`, `CLOCK_THREAD_CPUTIME_ID`, `clock_settime`, `clock_settime_ns`, `process_time`, `process_time_ns`, `pthread_getcpuclockid`, `thread_time`, `thread_time_ns`.
- `struct_time`: count, index, n_fields, n_sequence_fields, n_unnamed_fields, tm_gmtoff, tm_hour, tm_isdst, tm_mday, tm_min, tm_mon, tm_sec, tm_wday, tm_yday, tm_year, tm_zone.

### timeit

- `Timer`: print_exc.

### tokenize

- Module names: `AMPER`, `AMPEREQUAL`, `ASYNC`, `AT`, `ATEQUAL`, `AWAIT`, `CIRCUMFLEX`, `CIRCUMFLEXEQUAL`, `COLON`, `COLONEQUAL`, `COMMA`, `COMMENT`, `DEDENT`, `DOT`, `DOUBLESLASH`, `DOUBLESLASHEQUAL`, `DOUBLESTAR`, `DOUBLESTAREQUAL`, `ELLIPSIS`, `ENCODING`, `ENDMARKER`, `EQEQUAL`, `EQUAL`, `ERRORTOKEN`, `EXACT_TOKEN_TYPES`, `EXCLAMATION`, `FSTRING_END`, `FSTRING_MIDDLE`, `FSTRING_START`, `GREATER`, `GREATEREQUAL`, `INDENT`, `ISEOF`, `ISNONTERMINAL`, `ISTERMINAL`, `LBRACE`, `LEFTSHIFT`, `LEFTSHIFTEQUAL`, `LESS`, `LESSEQUAL`, `LPAR`, `LSQB`, `MINEQUAL`, `MINUS`, `NAME`, `NEWLINE`, `NL`, `NOTEQUAL`, `NT_OFFSET`, `NUMBER`, `N_TOKENS`, `OP`, `PERCENT`, `PERCENTEQUAL`, `PLUS`, `PLUSEQUAL`, `RARROW`, `RBRACE`, `RIGHTSHIFT`, `RIGHTSHIFTEQUAL`, `RPAR`, `RSQB`, `SEMI`, `SLASH`, `SLASHEQUAL`, `SOFT_KEYWORD`, `STAR`, `STAREQUAL`, `STRING`, `TILDE`, `TYPE_COMMENT`, `TYPE_IGNORE`, `VBAR`, `VBAREQUAL`, `tok_name`.
- `TokenInfo`: count, end, exact_type, index, line, start, string, type.

### types

- Module names: `AsyncGeneratorType`, `CellType`, `ClassMethodDescriptorType`, `CodeType`, `CoroutineType`, `FrameType`, `GetSetDescriptorType`, `MemberDescriptorType`, `MethodDescriptorType`, `MethodWrapperType`, `TracebackType`, `WrapperDescriptorType`, `coroutine`.

### typing

- `BinaryIO`: close, closed, fileno, flush, isatty, mode, name, read, readable, readline, readlines, seek, seekable, tell, truncate, writable, write, writelines.
- `IO`: close, closed, fileno, flush, isatty, mode, name, read, readable, readline, readlines, seek, seekable, tell, truncate, writable, write, writelines.
- `TextIO`: buffer, close, closed, encoding, errors, fileno, flush, isatty, line_buffering, mode, name, newlines, read, readable, readline, readlines, seek, seekable, tell, truncate, writable, write, writelines.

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

## 0.7.2 compatibility checkpoint

This release expands the existing 64 modules. It does not claim complete Python or standard-library compatibility.

- Argument parsing: subcommands, aliases, custom actions, argument files, intermixed options, and help formatting.
- Logging: three formatting styles, virtual-file handlers, record factories, handler lookup, custom loggers, and warning capture.
- Unit testing: fixture lifecycle, cleanup, subtests, warning/log assertions, test loading, and result handling.
- Dataclasses: InitVar, ClassVar, keyword-only fields, frozen attributes, slotted attribute restrictions, metadata, and replacement.
- Numeric APIs: Decimal exp, ln, log10, fractional powers, adjacent representable values, context exponent limits and flags, and Fraction constructors.
- IP addresses: private/global/reserved classification, mapped IPv6 behavior, transition addresses, network properties, and mixed sorting.
- Paths and tokenization: additional ntpath/posixpath functions, pathlib subclass propagation, and shlex source stacks.
- Runtime protocols: custom attribute setters/deleters, inherited native methods accessed through their class, exception arguments/notes, and unhashable objects.

### Remaining boundaries

- The inventory does not establish behavioral equivalence for every input, every method signature, or every combination of APIs. Fractional Decimal powers use guard-digit evaluation; fully correct rounding of every edge case is not established.
- Real operating-system resources, Windows filesystem semantics, environment variables, secure system randomness, processes, network calls, native libraries, threading, asynchronous execution, and arbitrary runtime source imports are not provided by standard Scratch blocks.
- Reflection does not yet expose full CPython code, frame, source, or traceback objects. Logging caller metadata and exception traceback rendering remain partial. Dynamic unittest discovery and asynchronous test cases remain unsupported.
- Virtual filesystem paths support ordinary files and directories; symbolic links, hard links, file ownership, and native junctions remain unavailable. Windows paths are lexical on the virtual POSIX platform.
- Dataclass slots restrict attribute assignment but do not reproduce CPython memory layout or weak references. Some Python object hashing and container comparison semantics remain partial. IP address mixed sorting uses portable numeric keys rather than CPython's internal object tuples.
- The 64-module showcase is available as one script and ten smaller projects generated by split_showcase.py. The full showcase exceeds the sharing-size target; the verification suite checks each smaller project against the 5,000,000-byte project JSON limit.
