#!/usr/bin/env python3
"""Re-run Presidio's value-weighted migration estimate.

Data:
  * Value-band table: mempool.space UTXO Set Report, block 892,385 (2025-04-14)
    https://research.mempool.space/utxo-set-report/
  * Full-set census: duncan0k/btc-exposure-index, block 975,019 (dumptxoutset)
    https://raw.githubusercontent.com/duncan0k/btc-exposure-index/main/results/975019/utxo-census-stats.json
  * Tip / supply: mempool.space + Blockchair, block 979,119 (2026-12-07)

All arithmetic is integer sats where possible; BTC values below are float for display.
"""
import json

# ---- 2025 bucket table (mempool.space report, block 892,385) -------------
# (label, lo_btc, hi_btc, count, value_btc)
BUCKETS = [
    ("0-1k sats",        0.0,      0.00001,  85_072_471,        419),
    ("1k-10k sats",      0.00001,  0.0001,   23_477_440,        890),
    ("10k-100k sats",    0.0001,   0.001,    28_164_561,     10_336),
    ("0.001-0.01 BTC",   0.001,    0.01,     19_806_497,     69_228),
    ("0.01-0.1 BTC",     0.01,     0.1,      11_402_239,    367_166),
    ("0.1-1 BTC",        0.1,      1.0,       4_155_076,  1_247_224),
    ("1-5 BTC",          1.0,      5.0,         821_114,  1_538_722),
    ("5-10 BTC",         5.0,      10.0,        115_954,    785_711),
    ("10-50 BTC",        10.0,     50.0,         98_901,  1_980_717),
    ("50-100 BTC",       50.0,     100.0,        52_454,  2_950_997),
    (">100 BTC",         100.0,    float("inf"),  24_154, 10_899_587),
]
TOTAL_COUNT_2025 = 173_190_861
TOTAL_VALUE_2025 = sum(b[4] for b in BUCKETS)

# ---- 2026 census (block 975,019) -----------------------------------------
CENSUS = {
    "height": 975_019,
    "utxos": 163_658_747,
    "btc": 2_010_920_736_373_994 / 1e8,
    "exposed_utxos": 100_367_587,
    "exposed_btc": 7_164_754_118_934_73 / 1e8,
    "classes": {
        # class: (utxos, btc, exposed_utxos, exposed_btc)
        "p2pkh":  (43_720_752, 4_502_293.80740877, 17_352_792, 1_162_510.90914428),
        "p2wpkh": (49_586_772, 8_310_066.70596942, 21_495_613, 2_137_831.71720213),
        "p2sh":   (11_715_505, 3_678_167.09519000,  5_375_697, 1_177_704.69056694),
        "p2wsh":  ( 2_838_697, 1_678_829.15190045,    463_944,   749_474.34475754),
        "p2tr":   (53_016_095,   222_545.28090965, 53_016_095,   222_545.28090965),
        "p2pk":   (    44_972, 1_714_618.81151705,     44_972, 1_714_618.81151705),
        "bare_multisig": (2_618_474, 68.36483714, 2_618_474, 68.36483714),
        "other":  (   117_480,   261_814.60074600,          0, 0.0),
    },
}

WU_BLOCK = 4_000_000          # consensus block weight limit (BIP-141)
BLOCKS_DAY = 144

# Input weights in WU from Presidio Table 1 / BIP-141 arithmetic.
IN_W = {"p2wpkh": 272, "p2pkh": 592, "p2pk": 460, "p2sh_p2wpkh": 272,
        "p2sh_multisig": 450, "p2wsh": 500, "p2tr_keypath": 230, "p2ms": 500}
# Value share by script class at block 892,385 (mempool report), used only to
# derive one value-weighted average input weight.
SCRIPT_VALUE_SHARE_2025 = {
    "p2tr": 0.0075, "p2pkh": 0.3287, "p2wpkh": 0.3102, "p2sh": 0.2125,
    "p2ms": 0.0017, "p2wsh": 0.0564, "p2pk": 0.0870,
}
AVG_IN_W = (
    SCRIPT_VALUE_SHARE_2025["p2tr"] * IN_W["p2tr_keypath"]
    + SCRIPT_VALUE_SHARE_2025["p2pkh"] * IN_W["p2pkh"]
    + SCRIPT_VALUE_SHARE_2025["p2wpkh"] * IN_W["p2wpkh"]
    + SCRIPT_VALUE_SHARE_2025["p2sh"] * IN_W["p2sh_multisig"]
    + SCRIPT_VALUE_SHARE_2025["p2ms"] * IN_W["p2ms"]
    + SCRIPT_VALUE_SHARE_2025["p2wsh"] * IN_W["p2wsh"]
    + SCRIPT_VALUE_SHARE_2025["p2pk"] * IN_W["p2pk"]
)
OUT_P2MR = 172               # OP_2 <32B> = 43 B output = 172 WU
OVERHEAD = 42                # version/locktime/counts + segwit marker/flag
WU_MOVE = AVG_IN_W + OUT_P2MR + OVERHEAD

# Post-quantum spend of one P2MR output: SLH-DSA-SHA2-128s, 7,856-byte sig.
PQ_SIG = 7_856
PQ_PUB = 32
PQ_SCRIPT = 35               # <32-byte pk> OP_CHECKSIG style leaf
PQ_CTRL = 33                 # depth-1 control block (1 + 32)
PQ_WITNESS = PQ_SIG + PQ_PUB + PQ_SCRIPT + PQ_CTRL + 3  # + stack item counts
WU_PQ_SPEND = 40 + 164 + OUT_P2MR + 2 + PQ_WITNESS       # base + non-witness input + output + witness


def cumulative():
    """Cumulative share from the top of the value table."""
    rows, cv, cc = [], 0.0, 0
    for label, lo, hi, count, val in reversed(BUCKETS):
        cv += val
        cc += count
        rows.append((label, lo, hi, count, val, cv, cc))
    return rows


def count_for_share(share):
    """Presidio's linear-within-bucket interpolation; returns (count, threshold_btc, bucket)."""
    target = share * TOTAL_VALUE_2025
    cv, cc = 0.0, 0
    for label, lo, hi, count, val in reversed(BUCKETS):
        if cv + val >= target:
            need = target - cv
            frac = need / val
            if hi == float("inf"):
                # Top bucket: interpolate on value density is undefined; use count fraction.
                add = frac * count
                threshold = None
            else:
                add = frac * count
                threshold = hi - frac * (hi - lo)  # uniform value density in the bucket
            return cc + add, threshold, label
        cv += val
        cc += count
    return cc, None, "all"


def days(n, wu, share):
    return n * wu / (share * WU_BLOCK) / BLOCKS_DAY


def fmt(n):
    return f"{n:,.0f}"


def main():
    rows = cumulative()
    print("## Reproduction on the 2025 table (block 892,385)")
    print(f"total outputs {fmt(TOTAL_COUNT_2025)}, value {TOTAL_VALUE_2025:,.0f} BTC")
    for r in rows:
        print(f"{r[0]:>14}  count {fmt(r[3]):>12}  value {r[4]:>10,.0f} BTC  "
              f"cum {100*r[5]/TOTAL_VALUE_2025:6.2f}%  cumcount {fmt(r[6])}")
    print()

    for s in (0.90, 0.98):
        n, thr, label = count_for_share(s)
        print(f"{s:.0%}: {fmt(n)} outputs, threshold {thr:.4f} BTC, bucket {label}")
        print(f"   days @25% {days(n, WU_MOVE, .25):.2f}  @100% {days(n, WU_MOVE, 1):.2f}")
        print(f"   days @25% batched b=10 {days(n, AVG_IN_W + 214/10, .25):.2f}  "
              f"b=100 {days(n, AVG_IN_W + 214/100, .25):.2f}")
        print(f"   PQ-spend days @25% {days(n, WU_PQ_SPEND, .25):.1f}  "
              f"@100% {days(n, WU_PQ_SPEND, 1):.1f}")
    n9775, _, _ = count_for_share(0.9775)
    print(f"97.75% (Presidio's 98%): {fmt(n9775)} outputs "
          f"(days @25% {days(n9775, WU_MOVE, .25):.2f}, @100% {days(n9775, WU_MOVE, 1):.2f})")
    print(f"avg input {AVG_IN_W:.1f} WU, move {WU_MOVE:.1f} WU, PQ spend {WU_PQ_SPEND} WU")
    print()

    ratio = CENSUS["utxos"] / TOTAL_COUNT_2025
    print(f"## Today (block {CENSUS['height']})")
    print(f"census {fmt(CENSUS['utxos'])} outputs, {CENSUS['btc']:,.0f} BTC; "
          f"scale vs 2025 = {ratio:.4f}")
    for s in (0.90, 0.98):
        n25, _, _ = count_for_share(s)
        n26 = n25 * ratio
        print(f"{s:.0%}: 2025 {fmt(n25)} -> today-scaled {fmt(n26)} (range {fmt(n26)}-{fmt(n25)})")
        for sh in (.25, 1.0):
            print(f"   @{sh:.0%}: move {days(n26, WU_MOVE, sh):.2f}d  "
                  f"b10 {days(n26, AVG_IN_W+21.4, sh):.2f}d  b100 {days(n26, AVG_IN_W+2.14, sh):.2f}d  "
                  f"PQ {days(n26, WU_PQ_SPEND, sh):.1f}d")
        tail = CENSUS["utxos"] - n26
        print(f"   tail {fmt(tail)} outputs: @25% {days(tail, WU_MOVE, .25):.0f}d, "
              f"@100% {days(tail, WU_MOVE, 1):.0f}d, batched100 @25% "
              f"{days(tail, AVG_IN_W+2.14, .25):.0f}d")
    print()
    ex = CENSUS["exposed_utxos"] / CENSUS["utxos"]
    exv = CENSUS["exposed_btc"] / CENSUS["btc"]
    print(f"exposed: {fmt(CENSUS['exposed_utxos'])} outputs ({ex:.1%}), "
          f"{CENSUS['exposed_btc']:,.0f} BTC ({exv:.1%})")
    print(f"p2pk {fmt(CENSUS['classes']['p2pk'][0])} outputs / "
          f"{CENSUS['classes']['p2pk'][1]:,.0f} BTC; bare multisig "
          f"{fmt(CENSUS['classes']['bare_multisig'][0])} / {CENSUS['classes']['bare_multisig'][1]:.2f} BTC")


if __name__ == "__main__":
    main()
