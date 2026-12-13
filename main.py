import os

ALL = 0x1FF
# For each cell: (row unit, column unit, box unit) indices into the 27 used-masks.
RCB = tuple((i // 9, 9 + i % 9, 18 + (i // 27) * 3 + (i % 9) // 3) for i in range(81))
UNITS = (tuple(tuple(r * 9 + c for c in range(9)) for r in range(9))
         + tuple(tuple(r * 9 + c for r in range(9)) for c in range(9))
         + tuple(tuple((br + dr) * 9 + bc + dc for dr in range(3) for dc in range(3))
                 for br in (0, 3, 6) for bc in (0, 3, 6)))
POP = tuple(bin(m).count('1') for m in range(512))
CH = {1 << d: str(d + 1) for d in range(9)}
BIT = {str(d + 1): 1 << d for d in range(9)}


def search(g, U, empties, RCB=RCB, ALL=ALL, UNITS=UNITS, POP=POP):
    # g: 81 placed bits (0 = empty); U: 27 used-masks (rows, cols, boxes).
    M = [0] * 81
    while True:
        # naked singles to a fixpoint; candidates recomputed from U
        while True:
            rest = []
            placed = False
            for i in empties:
                a, b, c = RCB[i]
                m = ALL ^ (U[a] | U[b] | U[c])
                if not m:
                    return None
                if m & (m - 1):
                    rest.append(i)
                    M[i] = m
                else:
                    g[i] = m
                    M[i] = 0
                    U[a] |= m
                    U[b] |= m
                    U[c] |= m
                    placed = True
            empties = rest
            if not placed:
                break
        if not empties:
            return g
        # hidden singles; M is exact here (last pass placed nothing) and only
        # grows stale-superset as this scan places, which keeps it sound
        hidden = False
        for k in range(27):
            once = twice = 0
            for i in UNITS[k]:
                m = M[i]
                twice |= once & m
                once |= m
            if once | U[k] != ALL:
                return None
            only = once & ~twice & ~U[k]
            while only:
                bit = only & -only
                only ^= bit
                for i in UNITS[k]:
                    if M[i] & bit:
                        break
                else:
                    return None
                a, b, c = RCB[i]
                if (U[a] | U[b] | U[c]) & bit:
                    return None
                g[i] = bit
                M[i] = 0
                U[a] |= bit
                U[b] |= bit
                U[c] |= bit
                hidden = True
        if hidden:
            empties = [i for i in empties if not g[i]]
            continue
        # guess on the cell with the fewest candidates; ties go to the last
        # such cell in index order (measured: far fewer guesses on puzzles
        # steered against a first-cell-wins search)
        best = empties[0]
        bn = 10
        for i in reversed(empties):
            n = POP[M[i]]
            if n < bn:
                best, bn = i, n
                if n == 2:
                    break
        m = M[best]
        a, b, c = RCB[best]
        rest = [i for i in empties if i != best]
        while m:
            bit = m & -m
            m ^= bit
            g2 = g[:]
            U2 = U[:]
            g2[best] = bit
            U2[a] |= bit
            U2[b] |= bit
            U2[c] |= bit
            r = search(g2, U2, rest)
            if r is not None:
                return r
        return None


def solve_puzzle(p):
    if '.' not in p:
        return p
    g = [0] * 81
    U = [0] * 27
    empties = []
    for i, ch in enumerate(p):
        if ch == '.':
            empties.append(i)
        else:
            m = BIT[ch]
            g[i] = m
            a, b, c = RCB[i]
            U[a] |= m
            U[b] |= m
            U[c] |= m
    r = search(g, U, empties)
    return ''.join([CH[m] for m in r])


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    name = [f for f in os.listdir(in_dir) if f.endswith('.in')][0]
    with open(os.path.join(in_dir, name)) as f:
        data = f.read().split()
    t = int(data[0])
    cache = {}
    out = []
    for p in data[1:1 + t]:
        s = cache.get(p)
        if s is None:
            s = cache[p] = solve_puzzle(p)
        out.append(s)
    with open(os.path.join(out_dir, name[:-3] + '.out'), 'w') as f:
        f.write('\n'.join(out) + '\n')
    # file is closed and flushed; skip interpreter teardown
    os._exit(0)


if __name__ == '__main__':
    main()
