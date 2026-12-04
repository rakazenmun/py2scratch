# Third-party notices

## CPython

Portions of the bundled standard-library implementations in
`pyscratch_compiler/stdlib/` are adapted from CPython 3.12. These include
`argparse.py`, `calendar.py`, `collections.py`, `configparser.py`, `csv.py`,
`decimal.py`, `difflib.py`, `inspect.py`, `ipaddress.py`, `random.py`,
`statistics.py`, `token.py`, `tokenize.py`, and `typing.py`.

Copyright and applicable license notices are retained in
[PSF-LICENSE.txt](PSF-LICENSE.txt). The MIT license applies to the project's own
contributions and does not supersede applicable third-party terms.

Upstream: [CPython](https://github.com/python/cpython)

### Summary of changes

The adapted implementations have been ported to a compiler and virtual machine
using standard Scratch 3 blocks. Changes include replacing native CPython
and operating-system dependencies with portable Python implementations,
adapting types and language constructs to the supported runtime, changing
input/output operations to use Scratch or the project-local virtual filesystem,
and adding compatibility helpers and differential test fixtures. APIs that
require unsupported platform services remain partial or unavailable.

These changes are not part of an official CPython release.

## Verification dependencies

The optional Node.js verification suite uses `scratch-vm`, `scratch-parser`,
and `scratch-storage`. They are installed separately by npm and are not
redistributed in this repository. Refer to their packages for their licenses.
