import os

PACK = bytes.maketrans(b'01.\n', b'1200')
FLIP = bytes.maketrans(b'01', b'10')
UNPACK = bytes.maketrans(b'12', b'\x00\x01')


def make_solver(n):
    # Build only prefixes starting with zero. Join halves of matching
    # weight, checking just the two possible triples across the seam.
    k = n // 2
    parts = [b'0']
    for _ in range(k - 1):
        parts = [s + t for s in parts for t in (b'0', b'1') if not s.endswith(t * 2)]
    groups = [[] for _ in range(k + 1)]
    for s in parts + [t.translate(FLIP) for t in reversed(parts)]:
        groups[s.count(b'0')].append(s)
    half = [s + t for s in parts for t in groups[s.count(b'1')]
            if s[-1] != t[0] or (s[-2] != s[-1] and t[0] != t[1])]
    lines = half + [s.translate(FLIP) for s in half]

    # Bit k represents lines[k]. Rows occupy indices 0..n-1 and columns
    # n..2n-1, so the same position masks work in either direction.
    full = (1 << len(lines)) - 1
    ones = [int(bytes(col), 2) for col in zip(*reversed(lines))] * 2
    masks = [(full ^ m, m) for m in ones]
    indices = list(range(n * 2))
    sides = indices[:n], indices[n:]

    def search(dom, blanks, queue, root=False):
        # Each blank links two lines. When all patterns agree on its
        # value, restrict the other line and retire the link at both ends.
        queued = [root] * (2 * n)
        for i in queue:
            queued[i] = False
            if not blanks[i]:
                continue
            choices = dom[i]
            zero, one = masks[i]
            keep = []
            for j in blanks[i]:
                hit = choices & ones[j]
                if hit and hit != choices:
                    keep.append(j)
                    continue
                reduced = dom[j] & (one if hit else zero)
                if not reduced:
                    return
                dom[j] = reduced
                blanks[j].remove(i)
                if not queued[j] and blanks[j]:
                    queued[j] = True
                    queue.append(j)
            blanks[i] = keep

        # Before branching, deductions preserve the promised solution.
        if root and not any(blanks):
            return dom
        best = 0
        options = 0
        for side in sides:
            # Completed lines each contribute one bit. Overlap means a
            # duplicate. Exclude those patterns from unfinished peers.
            used = 0
            active = []
            for i in side:
                if blanks[i]:
                    active.append(i)
                else:
                    used |= dom[i]
            if used.bit_count() + len(active) != n:
                return
            allowed = full ^ used
            for i in active:
                d = dom[i] & allowed
                dom[i] = d
                count = d.bit_count()
                if not count:
                    return
                # Take forced lines first, then maximize blanks per choice.
                score = len(blanks[i]) / count if count > 1 else n
                if score > best:
                    best = score
                    options = d
                    pos = i
        if not options:
            return dom
        # The last candidate can reuse the current state.
        while options:
            bit = options & -options
            options -= bit
            dom[pos] = bit
            if not options:
                return search(dom, blanks, [pos])
            result = search(dom.copy(), [b.copy() for b in blanks], [pos])
            if result:
                return result

    step = 3 * (n + 1)
    board = int((b'3' * n + b'0') * n, 8)
    lead = 1 << (step * n)

    def solve(rows):
        # Each octal digit holds two colour bits and a guard bit. The
        # newline is a blank separator that prevents horizontal wrapping.
        x = int(rows.translate(PACK), 8)
        while True:
            # Extend adjacent pairs and fill gaps between equal digits.
            h = x & (x >> 3)
            v = x & (x >> step)
            force = (h >> 3 | h << 6 | x >> 3 & x << 3 |
                     v >> step | v << (2 * step) | x >> step & x << step)
            y = x | (force >> 1 | force << 1) & board
            if x == y:
                break
            x = y
        # A leading 1 preserves initial blanks. Skip the resulting "0o1".
        flat = oct(x | lead).encode().translate(UNPACK)
        dom = [full] * (2 * n)
        blanks = [[] for _ in indices]
        for i, offset in enumerate(range(3, len(flat), n + 1)):
            d = full
            cells = blanks[i]
            pair = masks[i]
            for j, c in enumerate(flat[offset:offset + n], n):
                if c == 48:
                    cells.append(j)
                    blanks[j].append(i)
                else:
                    d &= masks[j][c]
                    dom[j] &= pair[c]
            dom[i] = d
        result = search(dom, blanks, indices.copy(), True)
        return b'\n'.join([lines[d.bit_length() - 1] for d in result[:n]])

    return solve


def main():
    src = os.getenv('MAKEFUN_INPUT_DIR', '/input')
    dst = os.getenv('MAKEFUN_OUTPUT_DIR', '/output')
    name, = os.listdir(src)
    with open(src + '/' + name, 'rb', buffering=0) as f:
        data = f.read()
    solvers = {}
    answers = {}
    output = []
    pos = data.index(10) + 1
    while pos < len(data):
        # Retain the LF separators for packing and use the whole grid
        # as the cache key for nonconsecutive repeats in a batch.
        start = data.index(10, pos) + 1
        n = int(data[pos:start])
        pos = start + n * (n + 1)
        rows = data[start:pos]
        if rows not in answers:
            if n not in solvers:
                solvers[n] = make_solver(n)
            answers[rows] = solvers[n](rows)
        output.append(answers[rows])
    with open(dst + '/' + name[:-3] + '.out', 'wb') as f:
        f.write(b'\n'.join(output) + b'\n')


if __name__ == '__main__':
    main()
    # Both files are closed, so no interpreter cleanup is needed.
    os._exit(0)
