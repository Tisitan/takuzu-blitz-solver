import os

FLIP = bytes.maketrans(b'01', b'10')


def make_solver(n):
    # Generate lines starting with zero, then complement them. A short
    # final run can be extended once. Either run can switch digits.
    short, long = [b'0'], []
    for _ in range(n - 1):
        short, long = ([s + (b'1' if s[-1] == 48 else b'0') for s in short + long],
                       [s + s[-1:] for s in short])
    half = [s for s in short + long if s.count(b'1') == n // 2]
    lines = half + [s.translate(FLIP) for s in half]
    # Each bit in a domain represents a legal line. For each position,
    # store the masks of the lines that place a zero or a one there.
    full = (1 << len(lines)) - 1
    masks = []
    for column in zip(*lines):
        ones = int(bytes(column[::-1]), 2)
        masks.append((full ^ ones, ones))

    # Rows come first, then columns. Each blank links two lines, with
    # an entry in both pending lists until its digit becomes known.
    size = 2 * n
    indices = list(range(size))
    limits = masks * 2
    ones_at = [one for _, one in limits]

    def search(domains, queue, pending, branch=False):
        # Initially all lines are queued. A branch starts with a single
        # changed line. Appending to the queue extends the current pass.
        scheduled = [not branch] * size
        while True:
            for i in queue:
                scheduled[i] = False
                cells = pending[i]
                if not cells:
                    continue
                choices = domains[i]
                zero, one = limits[i]
                rest = []
                for j in cells:
                    # Propagate only if every remaining line agrees.
                    with_one = choices & ones_at[j]
                    if not with_one:
                        smaller = domains[j] & zero
                    elif with_one == choices:
                        smaller = domains[j] & one
                    else:
                        rest.append(j)
                        continue
                    if not smaller:
                        return
                    domains[j] = smaller
                    pending[j].remove(i)
                    if not scheduled[j] and pending[j]:
                        scheduled[j] = True
                        queue.append(j)
                pending[i] = rest

            if not any(pending):
                # Before any guess, every move preserves the guaranteed
                # solution. A guessed completion must also pass distinctness.
                if branch and (len(set(domains[:n])) < n or len(set(domains[n:])) < n):
                    return
                return b'\n'.join(lines[d.bit_length() - 1] for d in domains[:n])

            # Remove fixed lines from the remaining domains on their side.
            used = [0, 0]
            queue = []
            best = len(lines) + 1
            for i, d in enumerate(domains):
                if not pending[i]:
                    side = i >= n
                    if used[side] & d:
                        return
                    used[side] |= d
            for i, cells in enumerate(pending):
                if cells:
                    d = domains[i]
                    reduced = d & ~used[i >= n]
                    if reduced != d:
                        if not reduced:
                            return
                        domains[i] = reduced
                        scheduled[i] = True
                        queue.append(i)
                    elif d.bit_count() < best:
                        best = d.bit_count()
                        index = i
            if queue:
                continue
            # No more deductions. Try the line with the fewest choices.
            options = domains[index]
            while options:
                choice = options & -options
                options ^= choice
                child = domains.copy()
                child[index] = choice
                result = search(child, [index], [row.copy() for row in pending], True)
                if result:
                    return result
            return

    def solve(rows):
        domains = [full] * size
        pending = [[] for _ in indices]
        for i, row in enumerate(rows):
            d = full
            cells = pending[i]
            pair = masks[i]
            for j, c in enumerate(row, n):
                if c == 46:
                    cells.append(j)
                    pending[j].append(i)
                else:
                    d &= limits[j][c - 48]
                    domains[j] &= pair[c - 48]
            domains[i] = d
        return search(domains, indices.copy(), pending)

    return solve


def main():
    src = os.getenv('MAKEFUN_INPUT_DIR', '/input')
    dst = os.getenv('MAKEFUN_OUTPUT_DIR', '/output')
    name, = os.listdir(src)
    with open(src + '/' + name, 'rb') as f:
        data = f.read().splitlines()
    pos = 1
    solvers = {}
    answers = {}
    output = []
    for _ in range(int(data[0])):
        n = int(data[pos])
        rows = tuple(data[pos + 1:pos + 1 + n])
        pos += n + 1
        if rows not in answers:
            if n not in solvers:
                solvers[n] = make_solver(n)
            answers[rows] = solvers[n](rows)
        output.append(answers[rows])
    with open(dst + '/' + name[:-3] + '.out', 'wb') as f:
        f.write(b'\n'.join(output) + b'\n')


if __name__ == '__main__':
    main()
    # Both files are closed. No interpreter cleanup is needed for this batch.
    os._exit(0)
