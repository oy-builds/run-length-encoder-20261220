"""Fastest run-length encoder.

Reads the single input file from the input directory (MAKEFUN_INPUT_DIR,
falling back to /input), encodes its one line of lowercase letters as
letter+count run pairs (aaabbc -> a3b2c1), and writes the result to the
matching .out file in the output directory (MAKEFUN_OUTPUT_DIR,
falling back to /output).
"""

import os

# Decimal spellings for run lengths 0..127, so the hot loop never has to
# format a number for the short runs that dominate the large tests.
_DIGITS = [str(i).encode() for i in range(128)]


def _pair(ch, count):
    """One encoded run: the letter byte followed by its decimal count."""
    if count < 10:
        return bytes((ch, 48 + count))
    if count < 128:
        return bytes((ch,)) + _DIGITS[count]
    return bytes((ch,)) + str(count).encode()


def _encode_plain(data):
    """Encode by scanning every byte once.

    This is the fastest general path: one tight loop, single-digit
    counts appended as raw bytes, longer counts taken from the table.
    """
    out = bytearray()
    append = out.append
    extend = out.extend
    digits = _DIGITS
    prev = data[0]
    count = 0
    for ch in data:
        if ch == prev:
            count += 1
        else:
            append(prev)
            if count < 10:
                append(48 + count)
            elif count < 128:
                extend(digits[count])
            else:
                extend(str(count).encode())
            prev = ch
            count = 1
    append(prev)
    if count < 10:
        append(48 + count)
    elif count < 128:
        extend(digits[count])
    else:
        extend(str(count).encode())
    return bytes(out)


_BLOCK = 256


def _encode_block(block):
    """Pre-encode one block for the cached path.

    Returns (body, head, first_ch, first_n, last_ch, last_n, single):
    `head` is the encoding of every run except the block's last one
    (kept pending so it can merge with the next block), `body` is
    `head` without its first run (used when that first run merges
    with the pending run from the previous block), and `single`
    marks a block that is one whole run.
    """
    out = bytearray()
    append = out.append
    extend = out.extend
    digits = _DIGITS
    prev = block[0]
    count = 0
    first_n = 0
    for ch in block:
        if ch == prev:
            count += 1
        else:
            if not first_n:
                first_n = count
            append(prev)
            if count < 10:
                append(48 + count)
            elif count < 128:
                extend(digits[count])
            else:
                extend(str(count).encode())
            prev = ch
            count = 1
    if not first_n:
        first_n = count
    head = bytes(out)
    first_len = 1 + (1 if first_n < 10 else len(str(first_n)))
    return (
        head[first_len:],
        head,
        block[0],
        first_n,
        prev,
        count,
        first_n == len(block),
    )


def _encode_cached(data):
    """Encode in 256-byte blocks, reusing encodings of repeated blocks.

    Periodic lines (alternating letters, the alphabet repeated) and
    lines with long runs repeat most of their blocks, so nearly every
    block is a dict hit instead of a 256-byte scan. The last run of
    each block stays pending until the next block shows whether it
    continues, which keeps runs that cross block boundaries exact.
    """
    cache = {}
    get = cache.get
    parts = []
    append = parts.append
    pend_ch = -1
    pend_n = 0
    for start in range(0, len(data), _BLOCK):
        block = data[start:start + _BLOCK]
        entry = get(block)
        if entry is None:
            entry = _encode_block(block)
            cache[block] = entry
        body, head, first_ch, first_n, last_ch, last_n, single = entry
        if single:
            if first_ch == pend_ch:
                pend_n += first_n
            else:
                if pend_n:
                    append(_pair(pend_ch, pend_n))
                pend_ch = first_ch
                pend_n = first_n
            continue
        if first_ch == pend_ch:
            append(_pair(first_ch, pend_n + first_n))
            append(body)
        else:
            if pend_n:
                append(_pair(pend_ch, pend_n))
            append(head)
        pend_ch = last_ch
        pend_n = last_n
    if pend_n:
        append(_pair(pend_ch, pend_n))
    return b"".join(parts)


def encode(data):
    """Return the run-length encoding of bytes `data` as bytes.

    Large inputs are sampled first: 96 evenly spaced blocks are
    checked for repeats and single-letter blocks. When at least 30%
    of the sample would be cache hits, the cached block path wins;
    otherwise the plain scan is faster and is used instead.
    """
    size = len(data)
    if size >= 16384:
        step = (size - _BLOCK) // 95
        seen = set()
        hits = 0
        for i in range(96):
            block = data[i * step:i * step + _BLOCK]
            if block in seen or block == block[:1] * _BLOCK:
                hits += 1
            seen.add(block)
        if hits >= 29:
            return _encode_cached(data)
    return _encode_plain(data)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    # Strip the line ending (LF, CRLF, or none) so it is never encoded.
    if data.endswith(b"\n"):
        data = data[:-1]
        if data.endswith(b"\r"):
            data = data[:-1]
    result = encode(data) if data else b""
    out_name = name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "wb") as fh:
        fh.write(result + b"\n")


if __name__ == "__main__":
    main()
