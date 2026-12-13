import os

ALL = 0x1FF
ROWS = tuple(tuple(r * 9 + c for c in range(9)) for r in range(9))
COLS = tuple(tuple(r * 9 + c for r in range(9)) for c in range(9))
BOXES = tuple(tuple((br + dr) * 9 + bc + dc for dr in range(3) for dc in range(3))
              for br in (0, 3, 6) for bc in (0, 3, 6))
UNITS = ROWS + COLS + BOXES
PEERS = tuple(tuple(sorted({j for u in UNITS if i in u for j in u} - {i})) for i in range(81))
BIT2DIG = {1 << d: str(d + 1) for d in range(9)}


def assign(cand, i, bit, queue):
    cand[i] = bit
    for p in PEERS[i]:
        m = cand[p]
        if m & bit:
            m ^= bit
            if not m:
                return False
            cand[p] = m
            if not m & (m - 1):
                queue.append(p)
    return True


def propagate(cand, queue):
    while True:
        while queue:
            i = queue.pop()
            if not assign(cand, i, cand[i], queue):
                return False
        # hidden singles
        for u in UNITS:
            once = 0
            twice = 0
            for i in u:
                m = cand[i]
                twice |= once & m
                once |= m
            if once != ALL:
                return False
            only = once & ~twice
            if only:
                for i in u:
                    m = cand[i] & only
                    if m and cand[i] != m:
                        if m & (m - 1):
                            return False
                        cand[i] = m
                        queue.append(i)
        if not queue:
            return True


def solve(cand, queue):
    if not propagate(cand, queue):
        return None
    best = -1
    bestn = 10
    for i in range(81):
        m = cand[i]
        if m & (m - 1):
            n = bin(m).count('1')
            if n < bestn:
                best, bestn = i, n
                if n == 2:
                    break
    if best < 0:
        return cand
    m = cand[best]
    while m:
        bit = m & -m
        m ^= bit
        c2 = cand[:]
        c2[best] = bit
        r = solve(c2, [best])
        if r is not None:
            return r
    return None


def solve_puzzle(p):
    cand = [ALL] * 81
    queue = []
    for i, ch in enumerate(p):
        if ch != '.':
            cand[i] = 1 << (ord(ch) - 49)
            queue.append(i)
    r = solve(cand, queue)
    return ''.join(BIT2DIG[b] for b in r)


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    name = [f for f in os.listdir(in_dir) if f.endswith('.in')][0]
    with open(os.path.join(in_dir, name)) as f:
        data = f.read().split()
    t = int(data[0])
    out = [solve_puzzle(p) for p in data[1:1 + t]]
    with open(os.path.join(out_dir, name[:-3] + '.out'), 'w') as f:
        f.write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
