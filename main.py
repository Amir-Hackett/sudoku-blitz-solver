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


PEERS = tuple(tuple(sorted({j for u in RCB[i] for j in UNITS[u]} - {i})) for i in range(81))


def search(g, U, M, empties, dirty, RCB=RCB, ALL=ALL, UNITS=UNITS, POP=POP, PEERS=PEERS):
    # g: 81 placed bits (0 = empty); U: 27 used-masks (rows, cols, boxes);
    # M: candidate masks, exact for every empty cell not in dirty.
    while True:
        # naked singles: recheck only the cells whose peers changed
        while dirty:
            nd = set()
            for i in dirty:
                if g[i]:
                    continue
                a, b, c = RCB[i]
                m = ALL ^ (U[a] | U[b] | U[c])
                if not m:
                    return None
                M[i] = m
                if not m & (m - 1):
                    g[i] = m
                    U[a] |= m
                    U[b] |= m
                    U[c] |= m
                    nd.update(PEERS[i])
            dirty = nd
        empties = [i for i in empties if not g[i]]
        if not empties:
            return g
        # hidden singles; M is exact here and only grows stale-superset as
        # this scan places, which keeps it sound
        for k in range(27):
            once = twice = 0
            for i in UNITS[k]:
                if not g[i]:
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
                    if not g[i] and M[i] & bit:
                        break
                else:
                    return None
                a, b, c = RCB[i]
                if (U[a] | U[b] | U[c]) & bit:
                    return None
                g[i] = bit
                U[a] |= bit
                U[b] |= bit
                U[c] |= bit
                dirty.update(PEERS[i])
        if dirty:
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
        while m:
            bit = m & -m
            m ^= bit
            g2 = g[:]
            U2 = U[:]
            g2[best] = bit
            U2[a] |= bit
            U2[b] |= bit
            U2[c] |= bit
            r = search(g2, U2, M[:], empties, set(PEERS[best]))
            if r is not None:
                return r
        return None


def solve_puzzle(p):
    # p: 81 chars, '1'..'9' placed, '.' or '0' empty
    if '.' not in p and '0' not in p:
        return p
    g = [0] * 81
    U = [0] * 27
    empties = []
    for i, ch in enumerate(p):
        m = BIT.get(ch)
        if m is None:
            empties.append(i)
        else:
            g[i] = m
            a, b, c = RCB[i]
            U[a] |= m
            U[b] |= m
            U[c] |= m
    r = search(g, U, [0] * 81, empties, set(empties))
    return ''.join([CH[m] for m in r])


# Batch singles: all puzzles side by side, one big integer per digit. Puzzle k
# holds bits 90k..90k+89: cell (r, c) is bit 90k + 10r + c, and bit 10r + 9 is
# a guard that stays 0 in every board, so a carry or borrow never leaves a row.
def _pat(f):
    return sum(1 << (10 * r + c) for r in range(9) for c in range(10) if f(r, c))


PAT = (_pat(lambda r, c: c < 9), _pat(lambda r, c: c == 9), _pat(lambda r, c: c == 0),
       _pat(lambda r, c: r == 0 and c < 9), _pat(lambda r, c: c in (0, 3, 6) and c < 9),
       _pat(lambda r, c: c in (0, 3, 6) and r in (0, 3, 6)))
TABLES = [str.maketrans('.123456789', ''.join(['1' if c == d else '0' for c in '.123456789']))
          for d in '123456789']


def batch_singles(puzzles):
    """Naked and hidden singles on every puzzle at once. Stops when a round
    places fewer cells than there are puzzles; returns 81-char grids with '0'
    in the cells still empty."""
    n = len(puzzles)
    big = ''.join(puzzles)
    # most significant bit first: the last puzzle's last cell becomes bit 0,
    # so reverse the text to put cell (r, c) of puzzle k at 90k + 10r + c
    text = '.'.join([big[i:i + 9] for i in range(0, 81 * n, 9)])[::-1]
    P = [int(text.translate(tb), 2) for tb in TABLES]
    rep = int(('0' * 89 + '1') * n, 2)
    CELLS, GUARD, LOW, ROW0, BOXCOL, BOXSEL = [x * rep for x in PAT]
    full = 0
    for X in P:
        full |= X
    E = CELLS ^ full
    while E:
        C = []
        ones = twos = 0
        for X in P:
            # cells that see digit X in their row, column or box
            g = (X + CELLS) & GUARD
            F = g - (g >> 9)
            a = X | (X >> 10)
            a |= a >> 20
            a |= a >> 40
            a = (a | (X >> 80)) & ROW0
            b = a | (a << 10)
            b |= b << 20
            b |= b << 40
            F |= b | (a << 80)
            t = (X | (X >> 1) | (X >> 2)) & BOXCOL
            u = (t | (t >> 10) | (t >> 20)) & BOXSEL
            v = u | (u << 1) | (u << 2)
            F |= v | (v << 10) | (v << 20)
            Cd = E ^ (E & F)
            C.append(Cd)
            twos |= ones & Cd
            ones |= Cd
        single = ones ^ twos
        new = 0
        for d in range(9):
            x = C[d]
            if not x:
                continue
            # rows: the 9-bit field holds exactly one candidate
            z = x & ((x | GUARD) - LOW)
            h = ((x + CELLS) ^ (z + CELLS)) & GUARD
            H = h - (h >> 9)
            # columns: once/twice folded over the 9 rows into row 0
            s = x >> 10
            tw = x & s
            o = x | s
            s = o >> 20
            tw |= (tw >> 20) | (o & s)
            o |= s
            s = x >> 80
            s2 = o >> 40
            tw |= (tw >> 40) | (o & s2) | ((o | s2) & s)
            o |= s2 | s
            a = (o ^ tw) & ROW0
            b = a | (a << 10)
            b |= b << 20
            b |= b << 40
            H |= b | (a << 80)
            # boxes: once/twice over three columns, then over three rows
            p1 = x >> 1
            p2 = x >> 2
            o = (x | p1 | p2) & BOXCOL
            tw = ((x & p1) | (x & p2) | (p1 & p2)) & BOXCOL
            o1 = o >> 10
            o2 = o >> 20
            TW = tw | (tw >> 10) | (tw >> 20) | (o & o1) | (o & o2) | (o1 & o2)
            u = (o | o1 | o2) & BOXSEL
            u ^= u & TW
            v = u | (u << 1) | (u << 2)
            H |= v | (v << 10) | (v << 20)
            Nd = x & (H | single)
            if Nd:
                P[d] |= Nd
                new |= Nd
        if new.bit_count() < n:
            break
        E ^= new
    # one hex digit per bit: digit d+1 where P[d] has the bit, 'a' on guards
    tot = int(format(GUARD, 'b'), 16) * 10
    for d in range(9):
        if P[d]:
            tot += (d + 1) * int(format(P[d], 'b'), 16)
    s = format(tot, 'x')[::-1].replace('a', '')
    return [s[i:i + 81] for i in range(0, 81 * n, 81)]


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    name = [f for f in os.listdir(in_dir) if f.endswith('.in')][0]
    with open(os.path.join(in_dir, name)) as f:
        data = f.read().split()
    t = int(data[0])
    lines = data[1:1 + t]
    # repeated puzzles are solved once
    uniq = list(dict.fromkeys(lines))
    part = batch_singles(uniq) if len(uniq) >= 16 else uniq
    res = {p: solve_puzzle(q) for p, q in zip(uniq, part)}
    with open(os.path.join(out_dir, name[:-3] + '.out'), 'w') as f:
        f.write('\n'.join([res[p] for p in lines]) + '\n')
    # file is closed and flushed; skip interpreter teardown
    os._exit(0)


if __name__ == '__main__':
    main()
