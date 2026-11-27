def open(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
    from _vfs import open as virtual_open
    return virtual_open(file, mode, buffering, encoding, errors, newline, closefd, opener)
