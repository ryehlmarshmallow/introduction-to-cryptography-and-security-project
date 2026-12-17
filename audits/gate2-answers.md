# Gate 2 — Independent Answers & Benchmark Audit

**Task:** `task-4` (tree `tree-db29d4e47d8b699e`; initial claim rev 1 → 2, follow-up re-claim rev 4 → 5)
**Auditor:** gate2-reviewer (hy4-flash), independent of the answers writer
**Dates:** 2026-12-17 initial review; 2026-12-17 follow-up re-audit after the author's I1/I2/I3 edits
**Scope constraint honoured:** the only file written by this audit is this report. The initial
scratch script lived in `/tmp/q3_sim.py` and was deleted; no scratch files were needed for the
follow-up. No git commit was made. No source, benchmark data, `.tex`, `.log`, or PDF file was
modified by this auditor.

## 1. Executive summary

**Verdict: PASS — no open findings.** All six lab questions are answered accurately and
completely. The three non-blocking wording findings from the initial review (I1 Q2 ratchet
formula, I2 Q6 timing caption, I3 Q3 table-column label) have all been **fixed and verified** in
the follow-up, with no new errors introduced. The Q3 chain analysis was independently
reproduced against the actual `messenger.py` and the table's `dh`/`N`/`PN` values matched the
simulation exactly; Q6's table and every ratio were recomputed from the raw 10-run data; the
rebuilt PDF is a clean 3-page A4 `pdflatex` build with byte-identical copies and correct
Vietnamese rendering.

## 2. Methodology and evidence base

- Read `Lab-Double-Ratchet-Chat.md` (questions 1–6, threat model, header/escrow spec),
  `answers/Answers.tex`, `answers/Answers.log`, `benchmark/question6_benchmark.txt`,
  `starter-code/project2/src/{messenger.py,lib.py,question_6_code.py}`,
  `starter-code/project2/tests/test_messenger.py` (for `gov_decrypt` and setup), and
  `Members.txt`. Re-read `Answers.tex` in full after the author's edits.
- **Q3/Q4 independent simulation (initial round):** wrote `/tmp/q3_sim.py` driving the real
  `MessengerClient` (CA-signed certificates, fresh ephemerals, in-order delivery of the exact
  five messages, decryption verified inline on every receive). Compared header fields and the
  private `_ConnectionState` counters; snapshotted Alice's state immediately after she received
  message 3 to test the Q4 theft claim. Q3/Q4 text was unchanged in the follow-up, so this
  evidence still applies.
- **Q6:** recomputed mean/median/stddev/min/max from the 10 raw rows in the benchmark file with
  Python `statistics`; recomputed all four ratios; ran `question_6_code.py` once as a
  directional sanity check (its times naturally differ; the benchmark file was not touched).
- **PDF (both rounds):** `sha256sum`, `pdfinfo`, `pdftotext -layout`, and full-text grep of
  `Answers.log`; re-run on the rebuilt artifacts in the follow-up.

## 3. Disposition of initial findings (all RESOLVED)

### I1 (was Info) — Q2 root-key formula — RESOLVED

- **Old text (initial):** `Answers.tex:54-58` claimed the root ratchet was "fed the same static
  DH secret at every step" with `rk_{i+1} = HKDF(rk_i, DH(d_A,d_B))`, implying repeated
  ratchet steps with a static DH input; `messenger.py:307` actually only ratchets on a new peer
  key, so the root stays frozen.
- **New text (`answers/Answers.tex:54-58`):** "If the parties never change their DH keys, no
  fresh DH entropy enters the session. Skipping DH ratchet steps entirely leaves the root at
  its initial value; even if the same static root KDF were re-run, it would only ever see the
  same DH secret: `rk_{i+1} = HKDF(rk_i, DH(d_A,d_B))` … **Our implementation stops ratcheting
  once a peer key repeats, so the root stays frozen; the conclusion is unchanged.**"
- **Verification:** the added sentence exactly matches the code path (`messenger.py:307`:
  `if header["dh"] != state.dhr_public` ⇒ `_dh_ratchet`), and the retained formula is now
  explicitly framed as a hypothetical ("even if … re-run"). Confirmed in the rebuilt PDF via
  `pdftotext` ("so the root stays frozen; the conclusion is unchanged."). The conclusions at
  `:60-62` (loss of conversation-wide forward secrecy; permanent loss of break-in recovery;
  local symmetric backward protection only) are unchanged and correct. No new error.

### I2 (was Minor) — Q6 RSA timing-method caption — RESOLVED

- **Old text (initial):** caption at `:119` and signing paragraph at `:135` said RSA timings
  "use preloaded keys and a precomputed hash"; but `question_6_code.py:57-61` computes
  `h = SHA256.new(...)` **inside** the timed signing block (only verification at `:65-72`
  reuses it).
- **New text:** caption (`Answers.tex:119`) — "RSA uses **preloaded keys, hashes inside the
  signing block, and reuses that hash for verification**"; signing paragraph (`:135`) —
  "whereas RSA uses **preloaded keys and hashes inside its signing block**."
- **Verification:** both statements now match `question_6_code.py:57-72` precisely; the
  ECDSA-wrapper caveat ("imports a DER private key and hashes with SHA-384"; `lib.py:258-261`,
  `:70-74`) is retained. PDF text confirms both phrasings render. No number or ratio changed
  (`:125-128` identical to the initial build). No new error.

### I3 (was Info) — Q3 table-column label — RESOLVED

- **Old text (initial):** column headed "Sending chain" with entries `Alice 1/Alice 1/Bob 1/
  Alice 2/Bob 2`, which could be misread as chain lengths.
- **New text:** `Answers.tex:74` — column headed **"Chain ID"**; table body at `:76-80` unchanged.
- **Verification:** PDF shows `No. | Sender | dh in header | Chain ID | N | PN` with the same
  five rows; the prose at `:85` still correctly states Alice's second chain and Bob's second
  chain each have length 1. Simulation-confirmed answer (Alice longest 2, Bob longest 1)
  unaffected. No new error.

## 4. Verified-correct areas (with current line references)

### Q1 — semantic security under infrequent DH ratcheting: PASS

- `Answers.tex:49` ("delaying the DH ratchet ... does not weaken the per-message encryption
  layer ... distinct, pseudorandom `mk_j` ... fresh random 128-bit IV ... complete header ...
  as associated data ... no message key is ever reused").
- Evidence: `messenger.py:139-140, 149, 153, 166-168` derives a fresh `mk` per message via
  `hmac_to_aes_key` (32 bytes ⇒ AES-256, `lib.py:168-186`), a fresh 16-byte IV via
  `gen_random_salt`, and binds `str(header)` as GCM AAD. Nonce/key uniqueness holds even inside
  one 10-message epoch; PRF + CDH + authenticated-`rk_0` assumptions are stated. The answer also
  correctly flags the *weakened* forward secrecy/break-in recovery as the real cost of delaying
  the DH step. No overclaim found.

### Q2 — static DH keys: PASS

- `Answers.tex:54-62` (including the I1 fix above). The nuance is intact: `:60` distinguishes
  the long-lived DH/certificate key (loss of conversation-wide forward secrecy) from a single
  advanced symmetric chain key ("if the adversary obtains only a current chain key after it has
  advanced, HMAC one-wayness and deletion of used message keys still hide earlier messages on
  that directional chain"), and `:62` correctly states break-in recovery fails permanently.

### Q3 — locker conversation chain lengths and DH boundaries: PASS

Simulation output (actual `messenger.py`, every message decrypted inline on receipt):

| No | Sender | `dh` | `N` | `PN` | Chain ID |
|:--:|:-------|:----:|:---:|:----:|:---------|
| 1 | Alice | A0 | 0 | 0 | Alice 1 |
| 2 | Alice | A0 | 1 | 0 | Alice 1 |
| 3 | Bob | B0 | 0 | 0 | Bob 1 |
| 4 | Alice | A1 | 0 | 2 | Alice 2 |
| 5 | Bob | B1 | 0 | 1 | Bob 2 |

- Four distinct ratchet public keys were observed (SHA-256 prefixes `546bff4419`,
  `4367c43575`, `dd3203e3e2`, `85d4a9b75d`), confirming the DH ratchet boundaries.
- Sending-chain runs from `_ConnectionState.ns`: Alice `[A0: 2, A1: 1]` → longest 2; Bob
  `[B0: 1, B1: 1]` → longest 1. Matches `Answers.tex:68, 76-80` exactly, including `PN = 2` on
  message 4 and `PN = 1` on message 5. The "message 4 carries a new DH key, so Bob ratchets
  before message 5" reasoning at `:85` is confirmed by `messenger.py:307-316`.

### Q4 — key theft just before message 4: PASS

- `Answers.tex:90-94`, including "Mallory obtains key material and recorded ciphertexts, not
  an already-decrypted plaintext chat log" and "The certificate key alone does not help:
  reaching the message-3 chain would also require the erased ratchet key `A0` and the old root
  and chain keys, and the KDFs cannot be inverted."
- Simulation snapshot after Alice received message 3: plaintext `The code is 4071.`; stored
  ratchet key was **A1**, not A0; state fields were only
  `root_key, dhs_private, dhs_public, dhr_public, send_chain_key, recv_chain_key, ns, nr, pn,
  skipped` (no message key, empty skipped cache); `recv_chain_key` was the one-way successor of
  the key that produced `mk3`.
- Cryptographic check: recomputing the chain requires `DH(a0, B0)`, but `a0` is erased and
  Bob's `b0` is unavailable; the stolen certificate key `s_A` only reproduces the old root
  `g^{s_A s_B}`, not `DH(a0, B0)`. `mk3 = HMAC(ck_3, c1)` cannot be obtained from
  `ck_4 = HMAC(ck_3, c2)`. Forward secrecy vs. break-in recovery distinction at `:94` correct.

### Q5 — government access against criminals and risks: PASS

- `Answers.tex:99-107`: application-level/cooperative nature, "one non-compliant sender
  suffices", non-escrowed clients and out-of-band/steganographic channels, plus mass
  surveillance, single point of compromise, retroactive exposure of stored escrow ciphertexts,
  and abuse/chilling effects. Technically sound and directly responsive. No overclaim.

### Q6 — ECDSA vs RSA table, arithmetic, and caveats: PASS

Every cell of `Answers.tex:125-128` was checked against `benchmark/question6_benchmark.txt:48-55`
and independently recomputed from the raw rows at `:33-42`:

| Operation | Answer table | Recomputed from raw data | Match |
|:--|:--|:--|:--:|
| ECDSA keygen | 1.78 (1.71; 1.66–2.42) | 1.78 / 1.71 / 0.23 / 1.66 / 2.42 | YES |
| ECDSA sign | 3.06 (2.96; 2.89–3.97) | 3.06 / 2.96 / 0.32 / 2.89 / 3.97 | YES |
| ECDSA verify | 3.59 (3.41; 3.33–4.47) | 3.59 / 3.41 / 0.40 / 3.33 / 4.47 | YES |
| RSA keygen | 5355.20 (4683.36; 784.88–14313.80) | 5355.20 / 4683.36 / 4344.61 / 784.88 / 14313.80 | YES |
| RSA sign | 8.25 (7.97; 7.93–10.63) | 8.25 / 7.97 / 0.84 / 7.93 / 10.63 | YES |
| RSA verify | 1.05 (1.02; 1.01–1.37) | 1.05 / 1.02 / 0.11 / 1.01 / 1.37 | YES |

Ratios recomputed: `5355.20/1.78 = 3008.5` (≈"about 3000", three orders of magnitude: OK);
`8.25/3.06 = 2.696` (≈2.7×, ECDSA faster: OK); `3.59/1.05 = 3.419` (≈3.4×, RSA verification
faster: OK); `512/96 = 5.333` (≈5.3× smaller: OK).

Encoding/platform claims: P-384 ⇒ 48-byte `r` + 48-byte `s` = 96-byte raw `r‖s` (PyCryptodome
binary encoding), correctly distinguished from DER; RSA-4096 PSS = 512 B; host CPU
`AMD Ryzen 7 7735HS`, `Python 3.13.13`, `pycryptodome 3.20.0`, 49-byte message, 10 runs — all
match `:4-8`. RSA keygen variance caveat (randomized prime search, right-skewed, mean sensitive
to slow runs, `sd = 4344.61`, median more stable) and wrapper-timing caveat are present,
correct, and now more precise (I2 fix). The verification-reversal explanation (small RSA
exponent vs. two P-384 scalar multiplications for ECDSA verification) is accurate.

One-run sanity check (not substituted for the benchmark): ECDSA keygen 2.22 ms / sign 3.93 ms /
verify 4.45 ms / 96 B; RSA keygen 1938.08 ms / sign 10.90 ms / verify 1.37 ms / 512 B.
Directions and magnitudes agree (RSA keygen's spread illustrated: 1938 ms here vs.
784.88–14313.80 ms in the benchmark).

### PDF / LaTeX integrity (rebuilt artifacts): PASS

- `sha256sum`: root `Answers.pdf` and `answers/Answers.pdf` are byte-identical —
  **`086bf322303a497278c4749f78da49ce36b0fcfb8eee43400eadc6fa6da2a8a9`** (the new hash
  reported by the author; the initial build's `46a0d74e…c1129a0` is superseded).
- `pdfinfo`: **3 pages**, **A4** (595.276 × 841.89 pt), pdfTeX-1.40.29, file size 216693 B,
  CreationDate Thu Dec 17 10:38:57 2026 +07.
- `pdftotext -layout`: all six questions present; group and names render correctly —
  `Group 8 (ộ i i)`, `Đào Minh Tâm`, `Đinh Tuấn Minh`, `Nguyễn Minh Hoàng` (matches
  `Members.txt`). The three fixes appear correctly in the rendered PDF: "so the root stays
  frozen; the conclusion is unchanged", "Chain ID" table header, and "hashes inside its
  signing block".
- `Answers.log`: grep for `Warning|Overfull|Underfull|Missing character|Emergenc|Error|! `
  returned no matches; page markers `[2]`, `[3…]`, and "Output written on Answers.pdf (3
  pages, 216693 bytes)". Compiled with `pdflatex` using `fontenc[T5,T1]` + `inputenc` +
  `lmodern` and local vntex T5 fonts; **no `fontspec` / XeLaTeX** (grep of `Answers.tex`
  confirmed none).
- Full source re-read found no new typo or mathematical inconsistency: Q2's formula is now
  explicitly hypothetical, Q3's `Chain ID` column matches the unchanged body, and the Q6
  caption/signing text agrees with `question_6_code.py`. `\vn{...}` T5 wrappers and
  `\textbullet` separators remain consistent.

### File-scope check: PASS

- The answers-writer artifacts are exactly the four allowed paths, with the follow-up build
  mtimes: `answers/Answers.tex` 10:38:49; `answers/Answers.pdf` and `answers/Answers.log`
  10:38:58; root `Answers.pdf` 10:38:58. No other file has an mtime in that window.
- `git status` shows one tracked modification, `starter-code/project2/src/messenger.py`
  (mtime 10:22) — the code deliverable from the code workstream, independently reviewed in
  `audits/gate1-code.md`, not an answers-writer edit. `benchmark/question6_benchmark.txt`
  remains at 10:15 (untouched), as do `README.md`, `Members.txt`, and `slides/`.
- No git commit was created by this audit.

## 5. Verdict

**PASS.** Six of six questions are answered accurately and completely. The simulation confirms
Alice's longest sending chain = 2 and Bob's = 1 with exact `dh`/`N`/`PN` values; the Q4
compromise claim holds under state inspection; all Q6 figures and ratios recompute exactly; and
the rebuilt PDF is a correct clean 3-page A4 build with matching hashes and correct Vietnamese
rendering. All three initial findings (I1–I3) are **resolved and verified**, and the edits
introduced no new errors. **No open findings; no further fixes required.**
