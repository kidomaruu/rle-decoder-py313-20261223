"""Fastest run-length decoder: dual-translate split, all C loops."""
import os
from operator import mul

# Letters -> space (leaves the counts), digits -> space (leaves the letters).
# split() then yields the two token lists; the trailing LF is whitespace to
# split(), so it needs no stripping.
_TO_COUNTS = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz", b" " * 26)
_TO_LETTERS = bytes.maketrans(b"0123456789", b" " * 10)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = os.listdir(in_dir)[0]
    fd = os.open(in_dir + "/" + name, os.O_RDONLY)
    data = os.read(fd, 1048576)  # at most 100k pairs * 8 bytes + LF
    os.close(fd)
    counts = data.translate(_TO_COUNTS).split()
    # Distinct count tokens are few (counts repeat heavily), so parse each
    # distinct token once and look the rest up: map(dict.__getitem__) beats
    # map(int) over 100k tokens, and covers any count with no fallback.
    parse = {t: int(t) for t in set(counts)}.__getitem__
    letters = data.translate(_TO_LETTERS).split()
    out = b"".join(map(mul, letters, map(parse, counts)))
    fd = os.open(out_dir + "/" + name.rsplit(".", 1)[0] + ".out",
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    view = memoryview(out)
    while view:
        view = view[os.write(fd, view):]
    os.write(fd, b"\n")  # separate write: no 1 MB copy to append the LF
    os.close(fd)


main()
