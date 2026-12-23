"""Fast run-length decoder.

Reads the single ``/input/<id>.in`` file (letter + decimal count pairs,
LF-terminated) and writes the decoded string plus one LF to
``/output/<id>.out``.

Strategy, chosen by the shape of the input:

* Uniform 1-digit counts: view the body as 16-bit pair codes
  (letter byte + digit byte) through a memoryview cast and look each
  code up in a flat table of prebuilt runs.  (All counts equal to 1
  short-circuits to the letters themselves.)
* Uniform 2-digit counts: same idea with tens/ones columns.
* General case: two C-level ``bytes.translate`` passes split the input
  into the letter stream and the count tokens; a per-letter dict maps
  each count token (as bytes, so no ``int()`` parsing) straight to the
  prebuilt run for counts up to 99, with a multiplication fallback for
  larger counts.

Tables are built lazily inside the branch that needs them so small or
uniform inputs never pay for the general-case dicts.
"""

import os
import sys

LETTERS = b"abcdefghijklmnopqrstuvwxyz"
TO_SPACE = bytes.maketrans(LETTERS, b" " * 26)
DIGIT_VALUE = bytes.maketrans(b"0123456789", bytes(range(10)))
TENS_VALUE = bytes.maketrans(
    b"0123456789", bytes([0, 10, 20, 30, 40, 50, 60, 70, 80, 90])
)


def build_runs(limit):
    """runs[letter][count] -> letter repeated count times, for count < limit."""
    runs = [None] * 97
    for letter in range(97, 123):
        base = bytes((letter,))
        runs.append([base * n for n in range(limit)])
    return runs


def decode(data):
    """Decode one LF-terminated RLE line (bytes) to bytes, without the LF."""
    body = len(data) - 1  # drop the trailing LF
    if body <= 0:
        return b""

    # Width of the first count: 1 or 2 makes a uniform-width layout
    # possible, which the stride slices below then verify in C.
    width = 1
    while width <= 7 and 48 <= data[width] <= 57:
        width += 1
    width -= 1

    if width == 1 and body % 2 == 0:
        letters = data[0:body:2]
        digits = data[1:body:2]
        if letters.isalpha() and digits.isdigit():
            if digits.count(49) == len(digits):  # every count is 1
                return letters
            # Flat table indexed by the 16-bit pair code.  The code's
            # byte order follows the machine, so build it to match.
            little = sys.byteorder == "little"
            table = [None] * (57 * 256 + 123 if little else 122 * 256 + 58)
            for letter in range(97, 123):
                base = bytes((letter,))
                for digit in range(1, 10):
                    if little:
                        table[letter + (48 + digit) * 256] = base * digit
                    else:
                        table[(48 + digit) + letter * 256] = base * digit
            codes = memoryview(data)[:body].cast("H")
            return b"".join([table[code] for code in codes])
    elif width == 2 and body % 3 == 0:
        letters = data[0:body:3]
        tens = data[1:body:3]
        ones = data[2:body:3]
        if letters.isalpha() and tens.isdigit() and ones.isdigit():
            runs = build_runs(100)
            tens = tens.translate(TENS_VALUE)
            ones = ones.translate(DIGIT_VALUE)
            return b"".join(
                [runs[l][t + o] for l, t, o in zip(letters, tens, ones)]
            )

    # General case: letters by deleting digits, count tokens by turning
    # letters into spaces and splitting.  A dict keyed by the count
    # token bytes avoids parsing every count with int().
    letters = data.translate(None, b"0123456789\n")
    counts = data.translate(TO_SPACE).split()
    keys = [str(n).encode() for n in range(1, 100)]
    table = [None] * 97
    for letter in range(97, 123):
        base = bytes((letter,))
        table.append(dict(zip(keys, [base * n for n in range(1, 100)])))
    try:
        # Fast path: every count is in the table (the common case).
        return b"".join([table[l][c] for l, c in zip(letters, counts)])
    except KeyError:
        # Some count is 100 or more; redo with a multiplication fallback.
        return b"".join(
            [table[l].get(c) or bytes((l,)) * int(c) for l, c in zip(letters, counts)]
        )


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    result = decode(data)
    with open("/output/" + name[:-3] + ".out", "wb") as f:
        f.write(result)
        f.write(b"\n")


main()
