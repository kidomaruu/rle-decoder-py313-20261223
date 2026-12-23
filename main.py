# RLE decoder: one dict lookup per run.
# Single-digit pairs are 2 bytes, so a uint16 memoryview cast turns them
# into integer token keys mapping straight to run bytes (no split).
# Chunks end on pair boundaries; a failing chunk falls back to a
# sparse-multi scan (pure segments still uint16, multi-digit pairs
# expanded singly) or, if multi-digit counts are frequent, to a dual
# bytes.translate + split token-cache / direct-multiply decode.
import os
from operator import add, mul

LETTER_SPACE = bytes.maketrans(b'abcdefghijklmnopqrstuvwxyz', b' ' * 26)
DIGIT_SPACE = bytes.maketrans(b'0123456789\n', b' ' * 11)
PATTERN = bytes.maketrans(b'abcdefghijklmnopqrstuvwxyz0123456789',
                          b'a' * 26 + b'1' * 10)


class IntCache(dict):
    def __missing__(self, key):
        letter, digit = key & 255, key >> 8
        if 97 <= letter <= 122 and 49 <= digit <= 57:
            run = bytes((letter,)) * (digit - 48)
            self[key] = run
            return run
        raise KeyError(key)


class BytesCache(dict):
    def __missing__(self, key):
        run = key[:1] * int(key[1:])
        self[key] = run
        return run


def general(data, cache):
    letters = data.translate(DIGIT_SPACE).split()
    counts = data.translate(LETTER_SPACE).split()
    tokens = len(letters)
    if tokens < 300 or (len(data) - 1 - tokens) * 20 >= 37 * tokens:
        return b''.join(map(mul, letters, map(int, counts)))
    return b''.join(map(cache.__getitem__, map(add, letters, counts)))


def sparse_or_general(data, int_cache, cache):
    n = len(data) - 1
    if data[:8192].translate(PATTERN).count(b'11') > 100:
        return general(data, cache)
    pattern = data.translate(PATTERN)
    parts = []
    view = memoryview(data)
    pos = search = multis = 0
    while True:
        hit = pattern.find(b'11', search)
        if hit < 0:
            break
        start = hit - 1
        while data[start] < 97:
            start -= 1
        end = hit + 1
        while end < n and data[end] < 97:
            end += 1
        if start > pos:
            parts.append(b''.join(map(int_cache.__getitem__,
                                       view[pos:start].cast('H'))))
        parts.append(data[start:start + 1] * int(data[start + 1:end]))
        pos = search = end
        multis += 1
        if multis > 64 and multis * 80 > pos:
            parts.append(general(data[pos:], cache))
            return b''.join(parts)
    if pos < n:
        parts.append(b''.join(map(int_cache.__getitem__,
                                   view[pos:n].cast('H'))))
    return b''.join(parts)


def decode(data):
    n = len(data) - 1
    if n < 2048:
        return general(data, BytesCache())
    int_cache = IntCache()
    cache = BytesCache()
    parts = []
    view = memoryview(data)
    pos = 0
    while pos < n:
        end = min(pos + 16384, n)
        if end < n:
            while data[end] < 97:
                end -= 1
        if (end - pos) % 2 == 0:
            try:
                parts.append(b''.join(map(int_cache.__getitem__,
                                           view[pos:end].cast('H'))))
                pos = end
                continue
            except KeyError:
                pass
        parts.append(sparse_or_general(data[pos:], int_cache, cache))
        break
    return b''.join(parts)


name = os.listdir('/input')[0]
data = os.read(os.open('/input/' + name, os.O_RDONLY), 1000001)
fd = os.open('/output/' + name.rsplit('.', 1)[0] + '.out',
             os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
os.writev(fd, [decode(data), b'\n'])
os._exit(0)
