"""
3AC Intermediate-Code Optimizer
Techniques implemented:
  1. Constant folding
  2. Constant propagation
  3. Common subexpression elimination
  4. Algebraic simplification
  5. Dead-code elimination
"""

# Ops that terminate a basic block (nothing may be propagated across them)
BLOCK_END = {"label", "goto", "if_false", "func", "endfunc",
             "call", "return", "param", "param_in"}

ARITH  = {"+", "-", "*", "/", "%"}
RELOP  = {"<", ">", "<=", ">=", "==", "!="}
# "=" is copy; "call", "param", "return", etc. handled specially

def is_int(x):
    if x is None:
        return False
    s = str(x)
    return (s.lstrip("-").isdigit())

def split_blocks(code):
    """Return list of (is_block, [quads]).  Non-block quads (labels,
       gotos, func/endfunc/call/return/param) are returned as singleton
       'barrier' groups so the driver can re-emit them untouched."""
    groups, cur = [], []
    for q in code:
        if q[0] in BLOCK_END:
            if cur:
                groups.append(("block", cur)); cur = []
            groups.append(("barrier", [q]))
        else:
            cur.append(q)
    if cur:
        groups.append(("block", cur))
    return groups

def fold_and_propagate(block):
    env = {}          # var -> constant string
    out, changed = [], False
    for op, a1, a2, res in block:
        if op in ARITH or op in RELOP:
            # substitute known constants
            l = env.get(a1, a1)
            r = env.get(a2, a2)
            if l != a1 or r != a2:
                changed = True
            # fold if both operands are integer constants
            if is_int(l) and is_int(r):
                try:
                    val = (int(int(l) / int(r)) if op == "/"                        # C-style: whole-number division
                           else int(l) - int(r) * int(int(l) / int(r)) if op == "%"   # C-style remainder
                           else int(eval(f"{int(l)}{op}{int(r)}")))   # int() turns True/False into 1/0
                    out.append(("=", str(val), None, res))
                    env[res] = str(val)
                    changed = True
                    continue
                except ZeroDivisionError:
                    pass
            out.append((op, l, r, res))
            env.pop(res, None)          # res no longer a known constant
        elif op == "=":
            s = env.get(a1, a1)
            if s != a1:
                changed = True
            out.append(("=", s, None, res))
            if is_int(s):
                env[res] = s
            else:
                env.pop(res, None)
        else:
            # should not occur inside a block, but be safe
            out.append((op, a1, a2, res))
    return out, changed

# Common subexpression elimination
def cse(block):
    table = {}        # (op, l, r) -> var holding that value
    out, changed = [], False
    for op, a1, a2, res in block:
        if op in ARITH or op in RELOP:
            key = (op, a1, a2)
            if key in table:
                out.append(("=", table[key], None, res))
                changed = True
            else:
                out.append((op, a1, a2, res))
                table[key] = res
            # invalidate any expression that used res as an operand
            for k in [k for k in table if res in (k[1], k[2])]:
                del table[k]
        elif op == "=":
            out.append((op, a1, a2, res))
            for k in [k for k in table if res in (k[1], k[2])]:
                del table[k]
        else:
            out.append((op, a1, a2, res))
    return out, changed

# Algebraic simplification
def algebraic(block):
    out, changed = [], False
    for op, a1, a2, res in block:
        # x + 0, x - 0, x * 1, x / 1  -> copy
        if op == "+" and a2 == "0":
            out.append(("=", a1, None, res)); changed = True; continue
        if op == "+" and a1 == "0":
            out.append(("=", a2, None, res)); changed = True; continue
        if op == "-" and a2 == "0":
            out.append(("=", a1, None, res)); changed = True; continue
        if op == "*" and a2 == "1":
            out.append(("=", a1, None, res)); changed = True; continue
        if op == "*" and a1 == "1":
            out.append(("=", a2, None, res)); changed = True; continue
        if op == "*" and (a1 == "0" or a2 == "0"):
            out.append(("=", "0", None, res)); changed = True; continue
        if op == "/" and a2 == "1":
            out.append(("=", a1, None, res)); changed = True; continue
        # x == x, x <= x, x >= x  -> 1 ;  x != x, x < x, x > x -> 0
        if op in ("==", "<=", ">=") and a1 == a2:
            out.append(("=", "1", None, res)); changed = True; continue
        if op in ("!=", "<", ">") and a1 == a2:
            out.append(("=", "0", None, res)); changed = True; continue
        out.append((op, a1, a2, res))
    return out, changed

# Dead-code elimination
def dead_code(function_quads, live_out):
    """function_quads: quads of one function body (no func/endfunc).
       live_out: set of variables live at function exit (params/return vals).
       Conservative: treats label/goto/if_false/call/param/return as
       barriers and does NOT delete around them."""
    # Build simple CFG-free conservative liveness: we only delete a
    # definition if its dest is not used later *in the same straight-line
    # region* and no barrier (label/goto/call/return) lies between the
    # definition and the end of the region without redefining it.
    live = set(live_out)
    kept_rev = []
    used_anywhere = {q[1] for q in function_quads} | {q[2] for q in function_quads}
    for q in reversed(function_quads):
        op, a1, a2, res = q
        if op == "label":
            kept_rev.append(q)
            live |= used_anywhere   # code can jump here, so anything read may still be needed
            continue

        if op == "goto":
            kept_rev.append(q)
            live |= used_anywhere   # a jump can go back to code that reads these
            continue

        if op == "if_false":
            kept_rev.append(q)
            live.add(a1)
            continue

        if op == "return":
            kept_rev.append(q)
            if a1 is not None:
                live.add(a1)
            continue
        if op == "param":
            kept_rev.append(q)
            if a1 is not None:
                live.add(a1)
            continue

        if op == "call":
            kept_rev.append(q)
            # call may read globals; conservatively keep everything live
            # and mark the destination as written (not a read)
            continue

        # normal arithmetic / copy
        uses = {a1, a2} if (op in ARITH or op in RELOP) else ({a1} if op == "=" else set())
        if res in live:
            kept_rev.append(q)
            live.discard(res)
            live |= uses
        # else: definition of res is dead, drop it

    kept_rev.reverse()
    return kept_rev

def dce_by_function(code, live_out):
    """Split code into function chunks, DCE each body, re-assemble."""
    out, body, fname, params = [], [], None, []

    def flush():
        nonlocal body, params
        if fname is not None:
            live = set(live_out) | set(params)
            out.append(("func", fname, len(params), None))
            for p in params:
                out.append(("param_in", None, None, p))
            out.extend(dead_code(body, live))
            out.append(("endfunc", fname, None, None))
        body, params = [], []

    for q in code:
        op = q[0]
        if op == "func":
            flush()
            fname = q[1]
            body = []
        elif op == "endfunc":
            flush()
            fname = None
        elif op == "param_in":
            params.append(q[3])
        else:
            body.append(q)
    flush()
    return out

def optimize(code, live_out=None):
    if live_out is None:
        live_out = set()

    # 1. block-local passes (fold+prop, cse, algebraic), repeated to fixpoint
    groups = split_blocks(code)
    new_code = []
    for kind, quads in groups:
        if kind == "barrier":
            new_code.extend(quads)
            continue
        block = quads
        for _ in range(4):                       # iterate to fixpoint
            block, c1 = fold_and_propagate(block)
            block, c2 = cse(block)
            block, c3 = algebraic(block)
            if not (c1 or c2 or c3):
                break
        new_code.extend(block)

    # 2. dead-code elimination (per function)
    new_code = dce_by_function(new_code, live_out)
    return new_code

def optimize_and_report(code):
    before = list(code)
    after = optimize(list(code))
    return before, after