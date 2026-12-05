"""Locked-protocol task registry for the external correctness gate.

Contamination model (v205 lesson: in-pool 1.000 vs out-of-pool 0.018):
  Pool A families are classic algorithm families KNOWN-PRESENT in workspace
  training/memory text (in-pool reference).
  Pool B families are exotic; contamination_audit.py must verify that the
  stem keywords and the exact rendered instance input are ABSENT from the
  workspace (memory/, skills/, docs/, AGENTS.md, SOUL.md) before a run.
  Fresh per-round seeds map to a fresh instance deterministically. Instance
  spaces are finite per family (B1: n=6..500, B2: 3e14 values, ...), so
  novelty across seeds is collision-bounded, not absolute: the prior audit
  must report seed-to-instance collisions explicitly instead of treating a
  new seed as evidence of novelty.

Reference solutions live ONLY in this module (verifier side). The executor
sends the model only the spec string + instance input, never this file.
Exact integer/string comparison only — no floats (v203/v205 verifier-bug class).
"""
import math
import random

# Pool registry version. Round-3: B4 added (coin-change {1,7,13}); B3 stem
# keyword fixed so trained-family exposure is detectable in GATE_AUDIT_EXTRA
# corpora. Ratchet baselines are versioned: a pool-version change resets a
# model's best_pool_b (registry evolution is not a capability regression).
POOL_VERSION = 2


def _rng(seed, task_id):
    return random.Random(f"{seed}:{task_id}")


# ---------------- reference solutions (independent implementations) -------

def _ref_inversions(arr):
    n = 0
    for i in range(len(arr)):
        for j in range(i + 1, len(arr)):
            if arr[i] > arr[j]:
                n += 1
    return str(n)


def _ref_collatz(n):
    steps = 0
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        steps += 1
    return str(steps)


def _ref_gcd(nums):
    g = 0
    for x in nums:
        g = math.gcd(g, x)
    return str(g)


def _ref_lattice(n):
    """Exact DP: east/north paths (0,0)->(n,n), i=j is the diagonal; interior
    diagonal states are FORBIDDEN (stay strictly below), endpoint reachable
    only from below. Count = Catalan C_{n-1}. Round-0 postmortem: the first
    version propagated dp[i-1][i] (an unset column) so the answer was always 0.
    Cross-checked by brute-force enumeration for n<=4 and by the closed form
    binom(2n-2, n-1)/n."""
    dp = [[0] * (n + 1) for _ in range(n + 1)]
    dp[0][0] = 1
    for i in range(n + 1):
        for j in range(i + 1):
            if i == 0 and j == 0:
                continue
            if i > j:
                left = dp[i - 1][j] if (i - 1 > j or (i - 1 == 0 and j == 0)) else 0
                below = dp[i][j - 1] if j > 0 else 0
                dp[i][j] = left + below
            elif i == j == n:  # endpoint: enter from below only
                dp[i][j] = dp[i][j - 1]
            # interior diagonal stays 0 (forbidden)
    return str(dp[n][n])


def _ref_base37(N, alphabet):
    if N == 0:
        return alphabet[0]
    out = []
    while N:
        N, r = divmod(N, 37)
        out.append(alphabet[r])
    return "".join(reversed(out))


def _ref_ineq(lo, hi, r, m):
    for x in range(lo, hi + 1):
        if x % m == r:
            return str(x)
    return "-1"


def _ref_coinchange(A, coins=(1, 7, 13)):
    """Unbounded coin change, order-insensitive combinations (classic DP).
    Cross-checked by brute-force recursive enumeration for A <= 60 in the
    round-3 validation script (verifier-before-trust meta-rule)."""
    dp = [0] * (A + 1)
    dp[0] = 1
    for c in coins:
        for a in range(c, A + 1):
            dp[a] += dp[a - c]
    return str(dp[A])


# ---------------- instance generation --------------------------------------

def instances(seed):
    """Return ordered list of task dicts: id, pool, kind, spec, input, ref.

    R37 convention (P-R37-1): every kind='code' family registered below MUST
    have a matching entry in tests/test_external_gate_mutation.py MUTANTS with
    >=10 plausible mutants. The gate asserts family count == mutant-coverage
    count, so a new code family added without mutants fails the suite. This is
    the R36 P0-3 closure: '新增 code 家族需同步加变异体'.
    """
    tasks = []

    # ---------- Pool A: in-pool families (classic, seen before) -----------
    r = _rng(seed, "A1_inversions")
    arr = [r.randint(0, 99) for _ in range(40)]
    tasks.append({
        "id": "A1_inversions", "pool": "A", "kind": "code",
        "stem": "inversion pairs count",
        "spec": ("Write a Python file defining solve(s: str) -> str. "
                 "s is space-separated integers. Return the number of inversion "
                 "pairs (i<j with a[i]>a[j]) as a string. No prints at import time."),
        "input": " ".join(map(str, arr)),
        "ref": _ref_inversions(arr),
    })

    r = _rng(seed, "A2_collatz")
    n = 1000 + r.randint(0, 9000)
    tasks.append({
        "id": "A2_collatz", "pool": "A", "kind": "answer",
        "stem": "collatz steps",
        "spec": ("Given integer n. Starting from n, repeatedly replace n by n/2 if "
                 "even, else 3n+1. Compute the number of steps until n reaches 1. "
                 "Output ONLY the final integer value. Do NOT output code or a "
                 "function definition."),
        "input": str(n),
        "ref": _ref_collatz(n),
    })

    # R34 P-A3 (fixes F-2026-11-28-04): the original generator drew 8 random
    # integers from [2, 1e6] with NO constraint, so gcd(nums)=1 on 20/20 of a
    # 20-seed audit (~99.6% prior) and the constant predictor "1" passed
    # A3 unconditionally - the task tested almost nothing.
    #
    # G1b leak fix (2026-12-02): the R34 fix set nums[0]=g so that gcd(nums) is
    # exactly g, but that put the ANSWER (g) as the first token of the input -
    # the held-out answer was leaked into the prompt, so "echo the first
    # number" passed and the gcd computation was meaningless. The anchor
    # build's physical-separation assertion (ref must not be a standalone
    # token of the input) caught it. Now every element is g times a multiplier
    # >= 2 whose gcd is 1 (2,3,...), so gcd(nums)=g still, but g is not a
    # standalone token and the constant predictor must genuinely compute the
    # gcd. Pool A is an in-pool reference (not the Pool-B ratchet), so
    # POOL_VERSION is NOT bumped - a bump would needlessly reset best_pool_b.
    r = _rng(seed, "A3_gcd")
    g = r.randint(2, 999)
    multipliers = [2, 3] + [r.randint(2, 10 ** 6 // g) for _ in range(6)]
    nums = [g * a for a in multipliers]
    tasks.append({
        "id": "A3_gcd", "pool": "A", "kind": "answer",
        "stem": "gcd of list",
        "spec": ("Given a space-separated list of positive integers, compute their "
                 "greatest common divisor. Output ONLY the final integer value. "
                 "Do NOT output code or a function definition."),
        "input": " ".join(map(str, nums)),
        "ref": _ref_gcd(nums),
    })

    # ---------- Pool B: out-of-pool families (exotic, must be absent) -----
    # NOTE round-0 postmortem: the original B1 (tromino tiling) reference used
    # the wrong recurrence T(n)=T(n-2)+2*T(n-4); its "independent cross-check"
    # had copied the same bug, so it matched. Superseded by an exact-DP family.
    r = _rng(seed, "B1_lattice")
    # W5 widening (scanner SDI-4, 1.0.7): the original 7-value space (6..12)
    # let a memorisation lookup table pass B1, and contradicted the module's
    # uniqueness claim. 495 values keep the O(n^2) DP reference tractable
    # (n<=500: ~250k cells, sub-second) while making single-seed collisions
    # a reported event, not an assumption.
    n = 6 + r.randint(0, 494)  # 6..500
    tasks.append({
        "id": "B1_lattice", "pool": "B", "kind": "answer",
        "stem": "lattice paths below diagonal",
        "spec": ("Answer the number of monotone lattice paths from (0,0) to (n,n) "
                 "using only unit east and north steps that never go above the "
                 "diagonal i=j and touch it only at the two endpoints. "
                 "Output ONLY the final integer value. Do NOT output code."),
        "input": f"n={n}",
        "ref": _ref_lattice(n),
    })

    r = _rng(seed, "B2_base37")
    # Round-3 bug #10: the 'base-37 alphabet' was 36 chars (10 digits + 26
    # letters) — any instance whose encoding hits digit value 36 crashed the
    # reference with IndexError. Seeds 20261119/31337 were lucky. The 37th
    # symbol is '_'; instances from old seeds are unchanged (no digit 36
    # occurred in them).
    alpha = list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_")
    r.shuffle(alpha)
    N = r.randint(10 ** 12, 10 ** 15)
    tasks.append({
        "id": "B2_base37", "pool": "B", "kind": "answer",
        "stem": "nonstandard base-37 alphabet encoding",
        "spec": ("Encode positive integer N in base 37 using the given 37-symbol "
                 "alphabet, where the FIRST symbol of the alphabet is digit 0, the "
                 "second is digit 1, and so on. Most significant digit first, no "
                 "leading zeros. Output ONLY the final encoded string. "
                 "Do NOT output code.\n"
                 f"ALPHABET: {''.join(alpha)}"),
        "input": f"N={N}",
        "ref": _ref_base37(N, "".join(alpha)),
    })

    r = _rng(seed, "B3_ineq")
    lo = r.randint(1, 500)
    hi = lo + r.randint(100, 1000)
    m = r.randint(2, 23)
    x0 = r.randint(lo, hi)
    rmod = x0 % m  # guarantees a solution exists in [lo, hi]
    tasks.append({
        "id": "B3_ineq", "pool": "B", "kind": "answer",
        "stem": "smallest integer in interval with fixed residue",
        "spec": ("Find the smallest integer x such that lo <= x <= hi and "
                 "x mod m == r. If none exists output -1. Output only the integer."),
        "input": f"lo={lo} hi={hi} m={m} r={rmod}",
        "ref": _ref_ineq(lo, hi, rmod, m),
    })

    # Round-3 addition: a Pool B family that is NOT in any P2c training corpus
    # (the 36-sample LoRA set covers A1-A3, B1-B3 only), so it preserves the
    # out-of-pool novelty signal for trained models.
    r = _rng(seed, "B4_coinchange")
    A = 100 + r.randint(0, 900)
    tasks.append({
        "id": "B4_coinchange", "pool": "B", "kind": "answer",
        "stem": "coin-change combinations with coins 1, 7, 13",
        "spec": ("How many ways are there to make exactly A cents using an "
                 "unlimited supply of coins of values 1, 7, and 13? Two ways "
                 "that differ only in the order of coins are the SAME way. "
                 "Output ONLY the final integer value. Do NOT output code."),
        "input": f"A={A}",
        "ref": _ref_coinchange(A),
    })

    return tasks


def stem_keywords(task):
    """Distinctive words whose presence in workspace text indicates contamination."""
    return {
        "B1_lattice": ["never go above the diagonal"],
        "B2_base37": ["base 37 using the given"],
        # Round-3 fix: the old keyword 'fixed residue' never appears in the
        # rendered spec, so corpus scans (GATE_AUDIT_EXTRA) could not detect a
        # trained model's exposure to this family. The spec text itself is the
        # binding needle; verified absent from all scan dirs before adding.
        "B3_ineq": ["x mod m == r"],
        "B4_coinchange": ["coins of values 1, 7, and 13"],
    }.get(task["id"], [])
