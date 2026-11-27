# API coverage

- Declared module-level names: **1248/1646 (75.8%)**.
- Declared class members: **1265/2115 (59.8%)**.
- Combined declared surface: **2513/3761 (66.8%)**.

This static inventory tracks declared or imported names (including stubs), not runtime compatibility. It excludes wildcard imports, constructor attributes, imported base classes, and dynamic factories. Actual behavior is tested separately using differential Scratch VM tests.

| Module | Top-level names | Class members |
| --- | ---: | ---: |
| `argparse` | 11/18 | 13/61 |
| `array` | 3/3 | 38/42 |
| `base64` | 20/22 | 0/0 |
| `binascii` | 14/30 | 0/6 |
| `bisect` | 6/6 | 0/0 |
| `calendar` | 45/47 | 144/174 |
| `cmath` | 30/30 | 0/0 |
| `codecs` | 44/44 | 37/43 |
| `collections` | 9/9 | 127/136 |
| `colorsys` | 6/6 | 0/0 |
| `configparser` | 19/23 | 70/144 |
| `contextlib` | 10/14 | 5/13 |
| `copy` | 3/4 | 0/3 |
| `copyreg` | 5/5 | 0/0 |
| `csv` | 21/21 | 34/34 |
| `dataclasses` | 12/13 | 0/17 |
| `datetime` | 9/9 | 78/96 |
| `decimal` | 37/40 | 107/177 |
| `difflib` | 12/12 | 13/18 |
| `fnmatch` | 4/5 | 0/0 |
| `fractions` | 1/1 | 3/11 |
| `functools` | 14/15 | 1/4 |
| `getopt` | 4/4 | 0/10 |
| `graphlib` | 2/2 | 6/9 |
| `gzip` | 5/5 | 15/32 |
| `heapq` | 8/13 | 0/0 |
| `html` | 2/2 | 0/0 |
| `inspect` | 44/107 | 14/106 |
| `io` | 22/24 | 72/82 |
| `ipaddress` | 15/19 | 80/135 |
| `itertools` | 20/20 | 0/1 |
| `json` | 7/7 | 0/0 |
| `keyword` | 4/4 | 0/0 |
| `logging` | 34/45 | 62/127 |
| `math` | 61/68 | 0/0 |
| `ntpath` | 21/44 | 0/0 |
| `operator` | 55/57 | 0/0 |
| `pathlib` | 6/7 | 200/279 |
| `posixpath` | 38/43 | 0/0 |
| `pprint` | 7/7 | 4/5 |
| `queue` | 6/7 | 27/36 |
| `quopri` | 4/4 | 0/0 |
| `random` | 25/26 | 24/50 |
| `re` | 30/32 | 31/61 |
| `reprlib` | 3/3 | 11/12 |
| `shlex` | 4/4 | 3/8 |
| `stat` | 81/100 | 0/0 |
| `statistics` | 20/22 | 13/16 |
| `string` | 12/12 | 8/17 |
| `stringprep` | 19/28 | 0/0 |
| `struct` | 8/8 | 0/3 |
| `sys` | 47/85 | 0/0 |
| `textwrap` | 6/6 | 2/6 |
| `time` | 26/38 | 0/16 |
| `timeit` | 4/4 | 3/4 |
| `token` | 73/76 | 0/0 |
| `tokenize` | 6/83 | 0/11 |
| `types` | 19/35 | 3/3 |
| `typing` | 97/106 | 2/70 |
| `unicodedata` | 12/23 | 0/14 |
| `unittest` | 11/22 | 0/0 |
| `uuid` | 9/27 | 15/20 |
| `warnings` | 8/9 | 0/0 |
| `zlib` | 28/31 | 0/3 |

## Reference names not detected by this inventory

### argparse

- `ArgumentError`: add_note, args, with_traceback.
- `ArgumentTypeError`: add_note, args, with_traceback.

### array

- `ArrayType`: buffer_info, clear.
- `array`: buffer_info, clear.

### base64

- Module names: `z85decode`, `z85encode`.

### binascii

- Module names: `ASCII85_ALPHABET`, `BASE32HEX_ALPHABET`, `BASE32_ALPHABET`, `BASE64_ALPHABET`, `BASE85_ALPHABET`, `BINHEX_ALPHABET`, `CRYPT_ALPHABET`, `URLSAFE_BASE64_ALPHABET`, `UU_ALPHABET`, `Z85_ALPHABET`, `a2b_ascii85`, `a2b_base32`, `a2b_base85`, `b2a_ascii85`, `b2a_base32`, `b2a_base85`.
- `Error`: add_note, args, with_traceback.
- `Incomplete`: add_note, args, with_traceback.

### calendar

- Module names: `standalone_month_abbr`, `standalone_month_name`.
- `IllegalMonthError`: add_note, args, with_traceback.
- `IllegalWeekdayError`: add_note, args, with_traceback.
- `HTMLCalendar`: formatmonthpage.
- `LocaleHTMLCalendar`: formatmonthpage.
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

- Module names: `InvalidWriteError`, `MultilineContinuationError`, `UNNAMED_SECTION`, `UnnamedSectionDisabledError`.
- `NoSectionError`: add_note, args, with_traceback.
- `DuplicateOptionError`: add_note, args, with_traceback.
- `DuplicateSectionError`: add_note, args, with_traceback.
- `NoOptionError`: add_note, args, with_traceback.
- `InterpolationError`: add_note, args, with_traceback.
- `InterpolationDepthError`: add_note, args, with_traceback.
- `InterpolationMissingOptionError`: add_note, args, with_traceback.
- `InterpolationSyntaxError`: add_note, args, with_traceback.
- `ParsingError`: add_note, args, combine, with_traceback.
- `MissingSectionHeaderError`: add_note, args, combine, with_traceback.
- `MultilineContinuationError`: add_note, append, args, combine, with_traceback.
- `UnnamedSectionDisabledError`: add_note, args, with_traceback.
- `InvalidWriteError`: add_note, args, with_traceback.
- `ConfigParser`: NONSPACECRE, OPTCRE, OPTCRE_NV, SECTCRE, clear, pop, popitem, setdefault, update.
- `RawConfigParser`: NONSPACECRE, OPTCRE, OPTCRE_NV, SECTCRE, clear, pop, popitem, setdefault, update.
- `SectionProxy`: clear, name, parser, pop, popitem, setdefault, update.
- `ConverterMapping`: GETTERCRE, clear, get, pop, popitem, setdefault.

### contextlib

- Module names: `AbstractAsyncContextManager`, `AsyncExitStack`, `aclosing`, `asynccontextmanager`.
- `AsyncExitStack`: aclose, callback, enter_async_context, enter_context, pop_all, push, push_async_callback, push_async_exit.

### copy

- Module names: `replace`.
- `Error`: add_note, args, with_traceback.

### dataclasses

- Module names: `InitVar`.
- `Field`: compare, default, default_factory, doc, hash, init, kw_only, metadata, name, repr, type.
- `FrozenInstanceError`: add_note, args, name, obj, with_traceback.
- `InitVar`: type.

### datetime

- `date`: max, min, resolution, strptime, timetuple.
- `datetime`: max, min, resolution.
- `time`: max, min, resolution, strptime.
- `timedelta`: max, min, resolution.
- `timezone`: max, min, utc.

### decimal

- Module names: `IEEEContext`, `IEEE_CONTEXT_MAX_BITS`, `SPEC_VERSION`.
- `Clamped`: add_note, args, with_traceback.
- `Context`: Emax, Emin, capitals, clamp, prec, rounding.
- `ConversionSyntax`: add_note, args, with_traceback.
- `Decimal`: conjugate, exp, from_number, imag, ln, log10, next_minus, next_plus, next_toward, real.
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

### fnmatch

- Module names: `filterfalse`.

### fractions

- `Fraction`: conjugate, denominator, from_decimal, from_float, from_number, imag, numerator, real.

### functools

- Module names: `Placeholder`.
- `partial`: args, func, keywords.

### getopt

- `GetoptError`: add_note, args, msg, opt, with_traceback.
- `error`: add_note, args, msg, opt, with_traceback.

### graphlib

- `CycleError`: add_note, args, with_traceback.

### gzip

- `BadGzipFile`: add_note, args, characters_written, errno, filename, filename2, strerror, with_traceback.
- `GzipFile`: detach, isatty, mtime, myfileobj, readinto, readinto1, readlines, truncate, writelines.

### heapq

- Module names: `heapify_max`, `heappop_max`, `heappush_max`, `heappushpop_max`, `heapreplace_max`.

### inspect

- Module names: `AGEN_CLOSED`, `AGEN_CREATED`, `AGEN_RUNNING`, `AGEN_SUSPENDED`, `Arguments`, `Attribute`, `BlockFinder`, `BufferFlags`, `CORO_CLOSED`, `CORO_CREATED`, `CORO_RUNNING`, `CORO_SUSPENDED`, `CO_ASYNC_GENERATOR`, `CO_COROUTINE`, `CO_GENERATOR`, `CO_HAS_DOCSTRING`, `CO_ITERABLE_COROUTINE`, `CO_METHOD`, `CO_NESTED`, `CO_NEWLOCALS`, `CO_NOFREE`, `CO_OPTIMIZED`, `CO_VARARGS`, `CO_VARKEYWORDS`, `ClassFoundException`, `ClosureVars`, `EndOfBlock`, `FrameInfo`, `GEN_CLOSED`, `GEN_CREATED`, `GEN_RUNNING`, `GEN_SUSPENDED`, `TPFLAGS_IS_ABSTRACT`, `Traceback`, `classify_class_attrs`, `currentframe`, `findsource`, `formatannotationrelativeto`, `formatargvalues`, `getabsfile`, `getargs`, `getargvalues`, `getasyncgenlocals`, `getasyncgenstate`, `getblock`, `getclosurevars`, `getcomments`, `getcoroutinelocals`, `getcoroutinestate`, `getframeinfo`, `getgeneratorlocals`, `getgeneratorstate`, `getinnerframes`, `getlineno`, `getouterframes`, `getsource`, `getsourcelines`, `indentsize`, `ispackage`, `markcoroutinefunction`, `stack`, `trace`, `walktree`.
- `ArgInfo`: args, count, index, keywords, locals, varargs.
- `Arguments`: args, count, index, varargs, varkw.
- `Attribute`: count, defining_class, index, kind, name, object.
- `BlockFinder`: tokeneater.
- `BoundArguments`: arguments, signature.
- `BufferFlags`: ANY_CONTIGUOUS, CONTIG, CONTIG_RO, C_CONTIGUOUS, FORMAT, FULL, FULL_RO, F_CONTIGUOUS, INDIRECT, ND, READ, RECORDS, RECORDS_RO, SIMPLE, STRIDED, STRIDED_RO, STRIDES, WRITABLE, WRITE, as_integer_ratio, bit_count, bit_length, conjugate, denominator, from_bytes, imag, is_integer, numerator, real, to_bytes.
- `ClassFoundException`: add_note, args, with_traceback.
- `ClosureVars`: builtins, count, globals, index, nonlocals, unbound.
- `EndOfBlock`: add_note, args, with_traceback.
- `FrameInfo`: code_context, count, filename, frame, function, index, lineno.
- `FullArgSpec`: annotations, args, count, defaults, index, kwonlyargs, kwonlydefaults, varargs, varkw.
- `Parameter`: annotation, default, kind, name.
- `Signature`: format, from_callable, parameters, return_annotation.
- `Traceback`: code_context, count, filename, function, index, lineno.

### io

- Module names: `Reader`, `Writer`.
- `UnsupportedOperation`: add_note, args, characters_written, errno, filename, filename2, strerror, with_traceback.
- `Reader`: read.
- `Writer`: write.

### ipaddress

- Module names: `functools`.
- `AddressValueError`: add_note, args, with_traceback.
- `IPv4Address`: ipv6_mapped, is_global, is_private, is_reserved.
- `IPv4Interface`: hostmask, ip, ipv6_mapped, is_global, is_private, is_reserved.
- `IPv4Network`: broadcast_address, compare_networks, hostmask, is_global, is_link_local, is_loopback, is_multicast, is_private, is_reserved, is_unspecified, num_addresses, prefixlen, reverse_pointer.
- `IPv6Address`: is_global, is_private, is_reserved, sixtofour, teredo.
- `IPv6Interface`: hostmask, ip, is_global, is_private, is_reserved, sixtofour, teredo.
- `IPv6Network`: broadcast_address, compare_networks, hostmask, is_global, is_link_local, is_loopback, is_multicast, is_private, is_reserved, is_site_local, is_unspecified, num_addresses, prefixlen, reverse_pointer.
- `NetmaskValueError`: add_note, args, with_traceback.

### itertools

- `chain`: from_iterable.

### logging

- Module names: `BufferingFormatter`, `FileHandler`, `captureWarnings`, `getHandlerByName`, `getHandlerNames`, `getLogRecordFactory`, `getLoggerClass`, `makeLogRecord`, `raiseExceptions`, `setLogRecordFactory`, `setLoggerClass`.
- `BufferingFormatter`: format, formatFooter, formatHeader.
- `FileHandler`: acquire, addFilter, close, createLock, emit, filter, flush, format, get_name, handle, handleError, name, release, removeFilter, setFormatter, setLevel, setStream, set_name, terminator.
- `Formatter`: converter, default_msec_format, default_time_format, formatException, formatMessage, formatStack, formatTime, usesTime.
- `Handler`: acquire, createLock, get_name, handleError, name, release, set_name.
- `Logger`: callHandlers, findCaller, getChildren, makeRecord, manager, root.
- `LoggerAdapter`: exception, getEffectiveLevel, hasHandlers, isEnabledFor, manager, name, setLevel, warn.
- `NullHandler`: acquire, createLock, get_name, handleError, name, release, set_name.
- `StreamHandler`: acquire, createLock, get_name, handleError, name, release, set_name.

### math

- Module names: `fma`, `fmax`, `fmin`, `integer`, `isnormal`, `issubnormal`, `signbit`.

### ntpath

- Module names: `ALLOW_MISSING`, `ALL_BUT_LAST`, `abspath`, `exists`, `expanduser`, `expandvars`, `getatime`, `getctime`, `getmtime`, `getsize`, `isdevdrive`, `isdir`, `isfile`, `isjunction`, `islink`, `ismount`, `isreserved`, `lexists`, `realpath`, `samefile`, `sameopenfile`, `samestat`, `supports_unicode_filenames`.

### operator

- Module names: `is_none`, `is_not_none`.

### pathlib

- Module names: `UnsupportedOperation`.
- `UnsupportedOperation`: add_note, args, with_traceback.
- `PurePath`: full_match, parser, with_segments.
- `PurePosixPath`: full_match, parser, with_segments.
- `PureWindowsPath`: full_match, parser, with_segments.
- `Path`: copy, copy_into, from_uri, full_match, info, move, move_into, parser, with_segments.
- `PosixPath`: copy, copy_into, from_uri, full_match, info, move, move_into, parser, with_segments.
- `WindowsPath`: absolute, chmod, copy, copy_into, cwd, exists, expanduser, from_uri, full_match, glob, group, hardlink_to, home, info, is_block_device, is_char_device, is_dir, is_fifo, is_file, is_junction, is_mount, is_socket, is_symlink, iterdir, lchmod, lstat, mkdir, move, move_into, open, owner, parser, read_bytes, read_text, readlink, rename, replace, resolve, rglob, rmdir, samefile, stat, symlink_to, touch, unlink, walk, with_segments, write_bytes, write_text.

### posixpath

- Module names: `ALLOW_MISSING`, `ALL_BUT_LAST`, `isdevdrive`, `isjunction`, `supports_unicode_filenames`.

### pprint

- `PrettyPrinter`: format.

### queue

- Module names: `ShutDown`.
- `Full`: add_note, args, with_traceback.
- `ShutDown`: add_note, args, with_traceback.
- `Queue`: shutdown.
- `PriorityQueue`: shutdown.
- `LifoQueue`: shutdown.

### random

- Module names: `SystemRandom`.
- `Random`: VERSION.
- `SystemRandom`: VERSION, betavariate, binomialvariate, choice, choices, expovariate, gammavariate, gauss, getrandbits, getstate, lognormvariate, normalvariate, paretovariate, randbytes, randint, random, randrange, sample, seed, setstate, shuffle, triangular, uniform, vonmisesvariate, weibullvariate.

### re

- Module names: `PatternError`, `prefixmatch`.
- `error`: add_note, args, with_traceback.
- `Pattern`: flags, groupindex, groups, pattern, prefixmatch, scanner.
- `Match`: endpos, lastgroup, lastindex, pos, re, regs, string.
- `RegexFlag`: as_integer_ratio, bit_count, bit_length, conjugate, denominator, from_bytes, imag, is_integer, numerator, real, to_bytes.
- `PatternError`: add_note, args, with_traceback.

### reprlib

- `Repr`: repr_frozenset.

### shlex

- `shlex`: error_leader, pop_source, punctuation_chars, push_source, sourcehook.

### stat

- Module names: `SF_DATALESS`, `SF_FIRMLINK`, `SF_RESTRICTED`, `SF_SETTABLE`, `SF_SUPPORTED`, `SF_SYNTHETIC`, `STATX_ATTR_APPEND`, `STATX_ATTR_AUTOMOUNT`, `STATX_ATTR_COMPRESSED`, `STATX_ATTR_DAX`, `STATX_ATTR_ENCRYPTED`, `STATX_ATTR_IMMUTABLE`, `STATX_ATTR_MOUNT_ROOT`, `STATX_ATTR_NODUMP`, `STATX_ATTR_VERITY`, `STATX_ATTR_WRITE_ATOMIC`, `UF_DATAVAULT`, `UF_SETTABLE`, `UF_TRACKED`.

### statistics

- Module names: `kde`, `kde_random`.
- `StatisticsError`: add_note, args, with_traceback.

### string

- `Formatter`: check_unused_args, convert_field, format, format_field, get_field, get_value, parse, vformat.
- `Template`: pattern.

### stringprep

- Module names: `b1_set`, `b3_exceptions`, `c22_specials`, `c6_set`, `c7_set`, `c8_set`, `c9_set`, `unicodedata`, `unicodedata_320`.

### struct

- `error`: add_note, args, with_traceback.

### sys

- Module names: `abi_info`, `activate_stack_trampoline`, `addaudithook`, `audit`, `breakpointhook`, `builtin_module_names`, `call_tracing`, `copyright`, `deactivate_stack_trampoline`, `flags`, `get_asyncgen_hooks`, `get_coroutine_origin_tracking_depth`, `get_lazy_imports`, `get_lazy_imports_filter`, `getallocatedblocks`, `getdlopenflags`, `getrefcount`, `getsizeof`, `getswitchinterval`, `getunicodeinternedsize`, `hash_info`, `int_info`, `is_remote_debug_enabled`, `is_stack_trampoline_active`, `lazy_modules`, `monitoring`, `remote_exec`, `set_asyncgen_hooks`, `set_coroutine_origin_tracking_depth`, `set_lazy_imports`, `set_lazy_imports_filter`, `setdlopenflags`, `setprofile`, `setswitchinterval`, `settrace`, `stdlib_module_names`, `thread_info`, `unraisablehook`.

### textwrap

- `TextWrapper`: sentence_end_re, unicode_whitespace_trans, wordsep_re, wordsep_simple_re.

### time

- Module names: `CLOCK_MONOTONIC_RAW`, `CLOCK_MONOTONIC_RAW_APPROX`, `CLOCK_PROCESS_CPUTIME_ID`, `CLOCK_THREAD_CPUTIME_ID`, `CLOCK_UPTIME_RAW`, `CLOCK_UPTIME_RAW_APPROX`, `clock_settime`, `clock_settime_ns`, `process_time`, `process_time_ns`, `thread_time`, `thread_time_ns`.
- `struct_time`: count, index, n_fields, n_sequence_fields, n_unnamed_fields, tm_gmtoff, tm_hour, tm_isdst, tm_mday, tm_min, tm_mon, tm_sec, tm_wday, tm_yday, tm_year, tm_zone.

### timeit

- `Timer`: print_exc.

### token

- Module names: `TSTRING_END`, `TSTRING_MIDDLE`, `TSTRING_START`.

### tokenize

- Module names: `AMPER`, `AMPEREQUAL`, `AT`, `ATEQUAL`, `CIRCUMFLEX`, `CIRCUMFLEXEQUAL`, `COLON`, `COLONEQUAL`, `COMMA`, `COMMENT`, `DEDENT`, `DOT`, `DOUBLESLASH`, `DOUBLESLASHEQUAL`, `DOUBLESTAR`, `DOUBLESTAREQUAL`, `ELLIPSIS`, `ENCODING`, `ENDMARKER`, `EQEQUAL`, `EQUAL`, `ERRORTOKEN`, `EXACT_TOKEN_TYPES`, `EXCLAMATION`, `FSTRING_END`, `FSTRING_MIDDLE`, `FSTRING_START`, `GREATER`, `GREATEREQUAL`, `INDENT`, `ISEOF`, `ISNONTERMINAL`, `ISTERMINAL`, `LBRACE`, `LEFTSHIFT`, `LEFTSHIFTEQUAL`, `LESS`, `LESSEQUAL`, `LPAR`, `LSQB`, `MINEQUAL`, `MINUS`, `NAME`, `NEWLINE`, `NL`, `NOTEQUAL`, `NT_OFFSET`, `NUMBER`, `N_TOKENS`, `OP`, `PERCENT`, `PERCENTEQUAL`, `PLUS`, `PLUSEQUAL`, `RARROW`, `RBRACE`, `RIGHTSHIFT`, `RIGHTSHIFTEQUAL`, `RPAR`, `RSQB`, `SEMI`, `SLASH`, `SLASHEQUAL`, `SOFT_KEYWORD`, `STAR`, `STAREQUAL`, `STRING`, `TILDE`, `TSTRING_END`, `TSTRING_MIDDLE`, `TSTRING_START`, `TYPE_COMMENT`, `TYPE_IGNORE`, `VBAR`, `VBAREQUAL`, `open`, `tok_name`.
- `TokenInfo`: count, end, exact_type, index, line, start, string, type.
- `TokenError`: add_note, args, with_traceback.

### types

- Module names: `AsyncGeneratorType`, `CapsuleType`, `CellType`, `ClassMethodDescriptorType`, `CodeType`, `CoroutineType`, `FrameLocalsProxyType`, `FrameType`, `GetSetDescriptorType`, `LazyImportType`, `MemberDescriptorType`, `MethodDescriptorType`, `MethodWrapperType`, `TracebackType`, `WrapperDescriptorType`, `coroutine`.

### typing

- Module names: `NoDefault`, `NoExtraItems`, `ReadOnly`, `TypeForm`, `TypeIs`, `disjoint_base`, `evaluate_forward_ref`, `get_protocol_members`, `is_protocol`.
- `ParamSpec`: evaluate_default, has_default.
- `TypeVar`: evaluate_bound, evaluate_constraints, evaluate_default, has_default.
- `TypeVarTuple`: evaluate_default, has_default.
- `BinaryIO`: close, closed, fileno, flush, isatty, mode, name, read, readable, readline, readlines, seek, seekable, tell, truncate, writable, write, writelines.
- `IO`: close, closed, fileno, flush, isatty, mode, name, read, readable, readline, readlines, seek, seekable, tell, truncate, writable, write, writelines.
- `TextIO`: buffer, close, closed, encoding, errors, fileno, flush, isatty, line_buffering, mode, name, newlines, read, readable, readline, readlines, seek, seekable, tell, truncate, writable, write, writelines.
- `TypeAliasType`: evaluate_value.

### unicodedata

- Module names: `UCD`, `block`, `extended_pictographic`, `grapheme_cluster_break`, `indic_conjunct_break`, `isxidcontinue`, `isxidstart`, `iter_graphemes`, `lookup`, `name`, `ucd_3_2_0`.
- `UCD`: bidirectional, category, combining, decimal, decomposition, digit, east_asian_width, is_normalized, lookup, mirrored, name, normalize, numeric, unidata_version.

### unittest

- Module names: `FunctionTestCase`, `IsolatedAsyncioTestCase`, `TextTestResult`, `addModuleCleanup`, `doModuleCleanups`, `enterModuleContext`, `installHandler`, `main`, `registerResult`, `removeHandler`, `removeResult`.

### uuid

- Module names: `Enum`, `MAX`, `NIL`, `SafeUUID`, `bytes_`, `getnode`, `int_`, `main`, `os`, `sys`, `time`, `uuid1`, `uuid3`, `uuid4`, `uuid5`, `uuid6`, `uuid7`, `uuid8`.
- `SafeUUID`: safe, unknown, unsafe.
- `UUID`: int, is_safe.

### warnings

- Module names: `deprecated`.

### zlib

- Module names: `DEF_BUF_SIZE`, `adler32_combine`, `crc32_combine`.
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
