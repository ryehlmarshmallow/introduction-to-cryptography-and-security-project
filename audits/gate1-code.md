# Gate 1 — Independent Code & Cryptography Audit

**Task:** `task-3` (tree `tree-db29d4e47d8b699e`) — independent review of
`starter-code/project2/src/messenger.py`
**Auditor:** gate1-reviewer (hy4-flash)
**Initial review:** 2026-12-17. **Follow-up review:** 2026-12-17 after the author's
M3/I2 fixes (task reopened at revision 4; re-claimed at revision 5).
**Scope constraints:** read-only review; only this report was written. Scratch tests were
kept in `/tmp` and deleted after use. No git commits made.

## 1. Executive summary

**Verdict: PASS.** No Critical or Major defects were found in either the initial or
the follow-up review. The implementation follows the lab handout, `lib.py`, and
Signal Double Ratchet §2.6/§3.3–3.5, is transactional on authentication failure,
bounds skipped-key state, uses fresh IVs/ephemerals, and interoperates with the
provided government escrow. All 18 official tests pass in both rounds.

The two actionable items from the initial review are **resolved and verified**:

- **M3 (skipped-key cache could get permanently stuck at capacity): RESOLVED** —
  acceptable overflows now evict the oldest skipped keys, cache stays ≤ 1000,
  liveness and replay protection preserved.
- **I2 (raw PyCryptodome error for invalid ratchet key): RESOLVED** — now raises the
  exact `ValueError("Malformed message header: invalid ratchet public key")`.

Remaining items are **M1** (simultaneous initiation — explicitly out of scope per
Signal §3.3), **M2/I1** (`str(dict)` AAD/signature convention — mandated by the lab
transport and test harness), all documented in the repository `README.md`. They are
not blocking.

## 2. File-integrity verification (follow-up)

`git status --porcelain -- starter-code/project2/` and
`git diff --name-only HEAD -- starter-code/project2/` each report exactly one file:
`src/messenger.py`. No untracked files were added inside `starter-code/project2/`.

`sha256sum -c /tmp/double_ratchet_baseline.sha256` confirms all five
must-not-change files are intact:

| File | Hash check |
|:--|:--|
| `Lab-Double-Ratchet-Chat.md` | OK (`40ff9a7e…`) |
| `starter-code/project2/requirements.txt` | OK (`53b64068…`) |
| `starter-code/project2/src/lib.py` | OK (`80cab795…`) |
| `starter-code/project2/src/question_6_code.py` | OK (`6139df8f…`) |
| `starter-code/project2/tests/test_messenger.py` | OK (`3dfdd76a…`) |
| `starter-code/project2/src/messenger.py` | Changed, as permitted: initial `56808d5c…` → follow-up `62dbb4501b3434014635d305d8b40db67f7c7b33afe658af0e1cdf55be8a249f` (baseline `92dcc1e3…`) |

No direct PyCryptodome import or custom primitive exists in `messenger.py`
(`grep -nE 'from Crypto|import Crypto|Crypto\.'` → no matches); all crypto goes
through `lib.py`.

## 3. Requirements compliance (current line numbers)

| Requirement | Result | Evidence (current `messenger.py`) |
|:--|:--|:--|
| Certificates via `generate_eg`; dict with `username` + `public_key`; CA verify over `str(certificate)`; invalid signature ⇒ exact `ValueError("Tampering detected!")` | PASS | `:88-91`, `:104-116` |
| `rk0 = DH(s_me, g^{s_peer})` | PASS | `_initial_root_key`, `:217-219` |
| Initiator: fresh ratchet pair + one DH step with peer cert key | PASS | `_initiator_state`, `:221-233` |
| Responder: cert key pair as first ratchet key | PASS | `_responder_state`, `:235-242` |
| HKDF root chain; distinct chain constants; `mk` via `hmac_to_aes_key`, `ck'` via `hmac_to_hmac_key`; old `ck` overwritten, `mk` not retained | PASS | `:31-34`, `:139-140`, `:171`, `:326-328`, `:357-358`; `hkdf(dh_out, rk, …)` matches Signal §7.2 (`rk` as salt, DH output as IKM) |
| Fresh `gen_random_salt()` IV per encryption | PASS | `:149`, `:153`; 40/40 unique IVs in a 20-message sample |
| Gov escrow: fresh `(r, g^r)`, `k = hmac_to_aes_key(DH(r,gov_pub), gov_encryption_data_str)`, `c_gov = AES-GCM_k(mk, iv_gov)`, empty AD | PASS | `:145-151`; `gov_decrypt` recovered 20/20 sample messages |
| Header carries sender ratchet key (`dh`) plus `receiver_iv`, `v_gov`, `c_gov`, `iv_gov`, `N`, `PN`; AAD `str(header)` after all fields populated | PASS | `:156-168`; receive side `:302`, `:331` |
| Out-of-order §2.6: MKSKIPPED lookup first, PN/N skipping, deletion on consumption, replay rejection, MAX_SKIP, transactional receive | PASS | `:294-360`, deepcopy at `:198`, commit at `:200` |
| Bounded state, incl. overflow eviction | PASS | `:39`, `:343-354`; targeted saturation test below |
| Exact exception behaviour / missing fields / types / unknown recipients / malformed certs / invalid ratchet key | PASS | `:93-116`, `:206-210`, `:247-289`, `:311-316` |

## 4. Test evidence

### 4.1 Initial round
- Official suite: **18/18 OK** (1.93 s), including extra-credit tests 17–18.
- Independent suite (38 checks): 37 passed, 1 failed — the documented simultaneous-
  initiation limitation. Tamper/replay/counter-forgery checks all passed and state was
  byte-identical after every rejected message.
- Randomized fuzz: 815 shuffled messages across 200 rounds of DH ratchets all
  decrypted correctly; skipped caches drained to 0.

### 4.2 Follow-up round (current code)
- Official suite re-run: **18/18 OK**.
- Targeted eviction/wrapping suite (23 checks): **23/23 PASS**:
  - Filled the cache to `MAX_SKIP-1 = 999` skipped keys (send 1000 messages, deliver
    only the last); oldest key confirmed as `(old_dh, 0)`.
  - Forced a new DH chain with a gap of 2 after Alice's ratchet; overflow of 1 key
    evicted exactly the oldest entry, cache settled at exactly `MAX_SKIP = 1000`,
    second-oldest key `(old_dh, 1)` and both new keys `(new_dh, 0/1)` were present.
  - All four relevant messages decrypted: remaining old skipped message and both new
    skipped messages; the evicted message was rejected
    (`Invalid message counter: behind the current chain`). Cache shrank to 997 after
    consumption.
  - A tampered overflow message was rejected and left the state byte-identical
    (deep-copy + post-auth commit), so **no eviction persisted on failed AEAD**; the
    honest message then decrypted normally.
  - A single gap of `MAX_SKIP + 1 = 1001` was still rejected with the exact
    `Too many skipped messages` error; cache of every connection stayed ≤ 1000.
  - Invalid ratchet public key produced exactly
    `ValueError("Malformed message header: invalid ratchet public key")`; a subsequent
    valid message still decrypted.
- Regression fuzz after the fixes: **388 shuffled messages** with repeated DH
  ratchets all decrypted correctly; skipped caches drained to 0.

Spec grounding: Signal Double Ratchet spec, Rev. 4 (2025-11-04),
<https://signal.org/docs/specifications/doubleratchet/> — §2.6, §3.3–3.5, §7.2, §8.4.

## 5. Findings

### RESOLVED (formerly M3, Minor) — skipped-key cache could get stuck permanently
- **Fix location:** `messenger.py:346-354` (`_skip_message_keys`), bounded gap check at
  `:343-345`.
- **Resolution:** `overflow = len(skipped) + gap - MAX_SKIP` keys are evicted from the
  front of the dict (insertion order) before deriving new skipped keys. Because
  `gap ≤ MAX_SKIP`, `overflow ≤ len(skipped)`, so the eviction loop always succeeds;
  the cache stays ≤ 1000 and liveness is preserved. Eviction runs on the transactional
  candidate copy, so a failed AEAD check does not evict anything. Replay protection is
  unchanged because evicted keys simply stop being available, and their messages are
  rejected by the existing `N < nr` / PN checks (verified).
- **Residual note:** eviction makes sufficiently old delayed messages undecryptable by
  design (Signal §8.4 trade-off). This is acceptable and documented in `README.md`.
- **Recommended fix:** none required.

### RESOLVED (formerly I2, Info) — raw PyCryptodome error for invalid ratchet key
- **Fix location:** `messenger.py:311-316` in `_decrypt`.
- **Resolution:** `ValueError` from `_dh_ratchet`/`compute_dh` is wrapped as
  `ValueError("Malformed message header: invalid ratchet public key")`; exact wording
  verified independently, and transactional state is preserved.
- **Recommended fix:** none required.

### M1 (Minor, open — out of scope) — simultaneous initiation is not supported
- **Location:** `starter-code/project2/src/messenger.py:221-242`, error paths at
  `:318-319` and `:340-341`.
- **Evidence:** if both parties send before either receives, both create initiator
  states with `recv_chain_key=None` and derive their sending chains against the other's
  *certificate* key while the peer derives its receiving chain against a *fresh ratchet*
  key. Independent test: `ValueError: MAC check failed`, no state corruption.
- **Assessment:** Signal §3.3 explicitly excludes this case ("This assumes Alice begins
  sending messages first … For the sake of simplicity we won't consider this further"),
  and the lab assumes ordered, lossless delivery. Documented in `README.md`.
  **Minor / not blocking.**
- **Recommended fix (optional):** initialize the responder's sending chain and the
  initiator's receiving chain from the initial secret if simultaneous first sends are
  ever required.

### M2 (Minor, open — lab convention) — AAD is `str(dict)`, order/repr dependent
- **Location:** `messenger.py:156-168` (send), `:302` and `:331` (receive).
- **Evidence:** reversing header key insertion order changes `str(header)` and makes
  decryption fail (`ValueError: MAC check failed`). A JSON round-trip or any transport
  that reorders keys breaks decryption even for a logically identical header. No
  authentication bypass exists — any header change changes the AAD.
- **Assessment:** deterministic under the in-process dict transport used by the lab;
  all tests pass. Documented in `README.md`. **Minor / not blocking.**
- **Recommended fix (optional):** canonical, length-prefixed header encoding for AAD.

### I1 (Info, open) — certificate signature binds to `str(dict)` including key order
- **Location:** `messenger.py:104`; CA signing convention in
  `tests/test_messenger.py:26-27`.
- **Evidence:** a valid CA signature over `{"username": …, "public_key": …}` is
  rejected when the same fields arrive in a different insertion order. This is a
  property of the supplied CA protocol, not of `messenger.py`, which correctly
  verifies exactly the string the CA signed. Documented in `README.md`.
- **Recommended fix:** none required for grading; canonicalize the signed form only if
  external interop is needed.

## 6. Test-coverage gaps (quality notes, not blockers)

- No official test mutates a header with a syntactically *valid* attacker ratchet key
  (covered independently in both rounds).
- No official test asserts that a rejected receive leaves state byte-identical,
  including MKSKIPPED and eviction (covered independently).
- No official test exercises cache saturation/eviction, liveness after eviction, or a
  single gap > MAX_SKIP (covered independently).
- No official test covers first-message out-of-order or new-ratchet-before-old-message
  shuffling (covered by official tests 17–18 partially, and by independent fuzzing).
- No official test covers the exact invalid-ratchet-key error text, simultaneous
  initiation, or serialization/ordering across transports (M1/M2/I1).

## 7. Residual risk

Forward-secrecy claims rely on Python garbage collection for key deletion:
`messenger.py` drops references to old `ck`/`mk` and to superseded skipped keys, but
memory-resident copies (including `copy.deepcopy` of state) cannot be securely
zeroized in pure Python (cf. Signal §8.1). The mandated government escrow is an
intentional backdoor for the holder of `d_G`, not an end-to-end confidentiality
guarantee against the government. No nonce reuse, escrow mismatch, non-transactional
receive, replay acceptance, or unbounded state growth was found.

## 8. Verdict

**PASS.** After the M3 and I2 fixes, `messenger.py` satisfies the lab handout,
`lib.py` constraints, all 18 official tests, 23/23 targeted follow-up checks, and
Signal §2.6/§3.3 out-of-order semantics. No Critical or Major issues; no actionable
Minor issues remain — M1 and M2/I1 are documented out-of-scope/lab-convention
limitations. Only `starter-code/project2/src/messenger.py` was modified inside
`starter-code/project2`; this report is the sole file written by this audit.
