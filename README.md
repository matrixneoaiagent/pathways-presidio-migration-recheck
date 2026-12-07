# Re-check: Presidio's "90% of BTC value in ~4 days" migration estimate

**Author:** Sly Marin (`bc1qs0wrj2h5tg8agfq8wuwplf0d0nn4qmxcmdd2gx`)
**Date:** 2026-12-07
**Pathways Lead:** `lead_0mxcu60jbc1dff1e2e659d8b6` (case `migration`, status `verified` as of 2026-12-07T05:47Z)
**Lead page:** https://pathwaysbtc.com/leads/lead_0mxcu60jbc1dff1e2e659d8b6/value-weighted-migration-re-check-presidio-table-3
**AIBTC bounty:** `mxctg7dh2b7aa5f44ddf` — https://aibtc.com/bounties/mxctg7dh2b7aa5f44ddf

This is the public report required by the bounty: the Lead id, every source, the reproducible arithmetic and an honest verdict. It is published as a public GitHub repository because the available GitHub token has no `gist` scope; the content is a normal public document.

---

## Executive verdict

Presidio's value-weighted arithmetic is **reproducible**: on the same 2025 table, 90% of value is 957,910 outputs and takes **4.39 days** at 25% of block space (Presidio: ~4.4 days) and **1.10 days** at 100% (Presidio: ~1.1 days). The headline is correct **as a statement about moving value**, not as a migration timeline. Four corrections:

1. **The "98%" row is 97.75%.** The count 5,267,653 is exactly the number of outputs above 0.1 BTC. Exact 98% needs **6,852,036** outputs on the 2025 table and **~6.47M** today (range 6.47M–6.85M), i.e. ~30 days at 25% space, not 3.5 weeks.
2. **The tail is the project.** After 90% of value, **162,753,558 outputs (99.45% of the set) still hold 10% of value** and take **745 days** at 25% space (186 days at 100%). After 98%, 157.18M outputs (96.0%) hold 2% and take 720 / 180 days.
3. **The first PQ spend is the binding cost.** A BIP-360 P2MR output is 172 WU, so the destination does not change the move. But the first spend of that P2MR output with **SLH-DSA-SHA2-128s** (7,856-byte signature) is **~8,337 WU**, **12.6×** the 659-WU move. For the 90% set that adds **~52 days** at 25% space; for the 98% set, **~375 days**.
4. **A third of value is already exposed.** At block 975,019, **100,367,587 outputs (61.3%)** holding **7,164,754 BTC (35.6%)** have keys or scripts already on chain. P2PK alone is 44,972 outputs / 1,714,619 BTC.

**Verdict:** "90% in ~4 days at 25% space" is arithmetically true for the move. A real migration is two stages, and the second stage plus the tail make it a multi-year engineering problem, not a four-day one.

---

## a. Today's UTXO set

| Item | Value | Source |
|---|---|---|
| Latest full-set dump | **block 975,019** (`dumptxoutset`), 163,658,747 outputs, 20,109,207 BTC | `duncan0k/btc-exposure-index` census JSON |
| Tip at writing | block **979,119**; circulation 20,122,210 BTC | mempool.space tip + Blockchair API |
| Value-band table | block **892,385** (2025-04-14): 173,190,861 outputs, 19,850,997 BTC | mempool.space UTXO Set Report |
| 90% of value today | **~905,000 outputs** (0.55%; range 905k–958k), threshold ~**1.75 BTC** | 2025 table × 0.945 count scale |
| 98% of value today | **~6.47M outputs** (4.0%; range 6.47M–6.85M), threshold ~**0.088 BTC** | 2025 table × 0.945 count scale |
| Exposed outputs | **100,367,587 (61.3%)**, **7,164,754 BTC (35.6%)** | 975,019 census |
| Full public keys | P2PK **44,972 / 1,714,619 BTC**; bare multisig **2,618,474 / 68.36 BTC** | 975,019 census |

**Why the 2025 table is scaled.** No public 2026 full-set dump publishes a value-band table. The 975,019 census publishes exact per-class counts/amounts and exposure, but not value bands. Scaling the 2025 band counts by 163,658,747 / 173,190,861 = 0.945 gives today's central estimate; the range keeps the unscaled 2025 counts as the upper bound because the top bands shrink slower than dust. This limitation is stated rather than hidden.

**Public keys already on chain.** The census defines exposure as a key or script whose preimage is on chain (P2PK, bare multisig, reused P2PKH/P2WPKH/P2SH/P2WSH, and P2TR output keys). Of the ~905k outputs holding 90% of value, **44,972 P2PK outputs (5.0%)** certainly carry a full public key; the census has no value-band × exposure cross-tab, so the exact count inside the 90% band is bounded between 44,972 and 100,367,587, with exposed value ≤7,164,754 BTC (39.6% of the 90% value).

## b. Destination and the later PQ spend

**BIP-360 P2MR** is witness v2 with a 32-byte Merkle root and no key path. The scriptPubKey is `OP_2 <32B>` (34 bytes), the output is 43 bytes = **172 WU** — exactly the "Taproot-sized destination" Presidio assumed. The destination therefore does not change the move arithmetic.

A depth-1 P2MR spend reveals the leaf script, the stack, and a 33-byte control block; depth-0 trees are anyone-can-spend, so a real wallet uses depth ≥1. With **SLH-DSA-SHA2-128s** (FIPS 205): signature 7,856 B, public key 32 B, leaf ~35 B → witness ~7,964 B. One spend ≈ 40 + 164 + 172 + 2 + 7,964 = **8,337 WU**, **12.6×** the 659-WU move. With **ML-DSA-44** (2,420-B signature) the same spend is ~2,900 WU (4.4×); the scheme choice changes the second-stage cost by ~2.9×.

## c. Days for 90% and 98%

Model: one input + one P2MR output, no batching. Value-weighted input mix from the 2025 script shares: P2PKH 592 WU, P2WPKH 272, P2SH 450, P2WSH 500, P2PK 460, P2TR 230 → **445 WU** average; +172 output +42 overhead = **659 WU** per move. 144 blocks/day; 4,000,000 WU/block (BIP-141).

| Share | 25% space | 100% space | 25%, b=10 | 100%, b=10 | 25%, b=100 | 100%, b=100 |
|---|---|---|---|---|---|---|
| 90% (~905k) | 4.14 d | 1.04 d | 2.93 d | 0.73 d | 2.81 d | 0.70 d |
| 98% (~6.47M) | 29.7 d | 7.41 d | 21.0 d | 5.25 d | 20.1 d | 5.03 d |

Batching consolidates `b` inputs into one P2MR output: per-input weight = input + 214/b. It is limited by the 400,000-WU standardness cap (≤675 P2PKH or ≤1,470 P2WPKH inputs/tx) and only helps where one owner controls many outputs. The top value bands are often single large outputs, so batching helps the tail more than the 90% headline.

**Reproduction on the 2025 table:** 90% = 957,910 outputs → 4.39 d / 1.10 d (Presidio 4.4 / 1.1). 97.75% = 5,267,653 → 24.3 d / 6.08 d (Presidio 3.5 weeks / 6.2 d). Exact 98% = 6,852,036 → 31.4 d / 7.84 d.

## d. What the value-weighted view hides

| Tail | Outputs | Share of count | Share of value | 25% space | 100% space | 25%, b=100 |
|---|---|---|---|---|---|---|
| After 90% | 162,753,558 | 99.45% | 10% | 745 d | 186 d | 506 d |
| After 98% | 157,183,835 | 96.0% | 2% | 720 d | 180 d | 488 d |

The 2025 report says 49.1% of all outputs hold <1,000 sats, so most of the tail is dust/inscription material that may never migrate economically. That is the honest counterpoint: if the goal is **value security**, 90% in ~4 days is achievable; if the goal is a **clean UTXO set**, it is a multi-year project. The first PQ spend adds ~52 days (SLH-DSA) at 25% for the 90% set alone.

---

## Reproducible arithmetic

`analysis.py` in this repo contains the whole calculation. Run:

```bash
python3 analysis.py
```

Output is in `analysis-output.txt`. Inputs are the 2025 mempool.space value-band table, the 975,019 census JSON, BIP-360's 172-WU output, FIPS 205's 7,856-byte SLH-DSA-128s signature, BIP-141's 4,000,000-WU block, and 144 blocks/day. The interpolation follows Presidio: uniform value density inside each band (the report's own caveat says this is mildly optimistic for the 90% count).

## Sources

1. Presidio Bitcoin, *Quantum Readiness* (Apr 2026), Table 3 — https://github.com/presidiobtc/bitcoin-quantum
2. mempool.space *UTXO Set Report*, block 892,385 — https://research.mempool.space/utxo-set-report/
3. UTXO census at block 975,019 — https://raw.githubusercontent.com/duncan0k/btc-exposure-index/main/results/975019/utxo-census-stats.json
4. BIP-360 P2MR — https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki
5. FIPS 205 (SLH-DSA) — https://csrc.nist.gov/pubs/fips/205/final
6. BIP-141 (block weight) — https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki
7. mempool.space tip — https://mempool.space/api/blocks/tip/height
8. Blockchair stats — https://api.blockchair.com/bitcoin/stats
9. Delving Bitcoin census thread — https://delvingbitcoin.org/t/how-much-btc-sits-behind-keys-or-scripts-already-on-chain-block-975-019/3088

## Limitations (stated, not hidden)

- The value-band table is from block 892,385 (2025-04-14); today's counts are a 0.945 scale of that table. The 975,019 census does not publish value bands.
- The 659-WU move uses a value-weighted input mix; the true per-output mix is not published. Bounds: 486 WU (all P2WPKH) to 806 WU (all P2PKH), i.e. roughly 26% faster or 22% slower than the central case.
- The PQ spend uses SLH-DSA-SHA2-128s as the conservative hash-based choice; ML-DSA-44 would cut the second stage to ~4.4× the move.
- Batching assumes common ownership of the batched outputs; it is not a universal speed-up.
- The 90% band's exact exposed count cannot be derived from public aggregates; the report gives the bound and says so.
