# Gate 3 — Independent Slides / Script / LaTeX / Repo-Hygiene Audit

- **Task:** `task-5` (revision claimed: 2) · **Timeline:** `tree-db29d4e47d8b699e`
- **Auditor:** `gate3-reviewer` (hy4-flash, independent)
- **Date:** 2026-12-17 (Asia/Saigon)
- **Scope:** read-only audit of the repository; the only file written is this report. All renders,
  recompiles, text dumps and archives were kept under `/tmp/gate3-verify/` and deleted afterwards.
- **Note on mid-audit change:** the parent updated `answers/Answers.tex` and rebuilt `Answers.pdf`
  during this audit. All consistency checks below were redone against the updated file.
  Verified `sha256sum` of both `Answers.pdf` and `answers/Answers.pdf` =
  `086bf322303a497278c4749f78da49ce36b0fcfb8eee43400eadc6fa6da2a8a9`.

## Verdict

**PASS.** No Critical, Major or Minor defects found. Four informational observations are recorded
below; none blocks delivery.

---

## 1. LaTeX / build

| Check | Evidence | Result |
|---|---|---|
| Engine | Both logs start `This is pdfTeX ... (preloaded format=pdflatex)`; PDF producers `pdfTeX-1.40.29`; `grep -Ei 'fontspec\|xelatex\|lualatex'` on `main.tex`, `Answers.tex`, theme `.sty` → no matches | pdflatex only ✓ |
| Reproducible clean compile | Copied `slides/` and `answers/` to `/tmp/gate3-verify/`, ran `pdflatex -interaction=nonstopmode -halt-on-error` twice-equivalent from clean state; exit 0 for both, zero `^!` / error lines | ✓ |
| `slides/main.log` | `Overfull` 0, `Undefined` 0, `Missing character` 0, `LaTeX Warning` 0, `Package Warning` 0, `^!` 0. Exactly **one** `Underfull \hbox (badness 1533) in paragraph at lines 125--125` — the AES-256-GCM line; benign, no visible defect on slide 3. | ✓ |
| `answers/Answers.log` | Zero matches for error/undefined/missing/overfull/underfull/warning | ✓ |
| Slide geometry | `pdfinfo slides/main.pdf`: 16 pages, `453.543 x 255.118 pts` → ratio 1.777777, i.e. exactly 16:9 (`aspectratio=169` in `main.tex`) | ✓ |
| Answers geometry | `pdfinfo Answers.pdf`: 3 pages, `595.276 x 841.89 pts` = A4 | ✓ |
| Vietnamese encoding | `[T5,T1]{fontenc}` + `lmodern`, `\vn{...}` scoped to name tokens; no `fontspec` | ✓ |

## 2. Visual QA (all 16 pages rendered at 150 dpi)

`pdftoppm -png -r 150 slides/main.pdf /tmp/gate3-verify/render/slide` produced 16 PNGs
(`slide-01.png` … `slide-16.png`, each 945×532 px); **every one was opened and inspected** with the
image reader.

| Page(s) | Content inspected | Result |
|---|---|---|
| 1 | Title slide: "End-to-End Encrypted Chat" / "Double Ratchet"; `Group 8 (ộ i i)`; names `Đào Minh Tâm`, `Đinh Tuấn Minh`, `Nguyễn Minh Hoàng` | Diacritics all render correctly (ộ, Đ, à, â, ấ, ỹ, à, ờ); no clipping ✓ |
| 2–4 | Threat model two columns + "Design answer" box; building-block boxes + certificate-flow arrows; session-setup boxes and `rk0` formula | No clipping/overlap; design box clears the footer rule; formulas legible ✓ |
| 5–6 | TikZ double-ratchet diagram (root chain, send/recv chains, crossed-out used `mk`s); four-step DH-ratchet ladder + "why the step heals" bullets | Arrows/boxes legible, no collisions; text density good ✓ |
| 7–8 | Header fields → `AAD = str(header)` → AES-256-GCM flow; escrow 4-box chain, formula, receiver/government/outsider cards | Legible; `str(header)` and "empty AD" visible; no footer collision ✓ |
| 9–10 | Out-of-order `m0..m3` diagram, `m2 first`, cache boxes, five bullets; state table + design choices | Arrows clear; no clipping ✓ |
| 11–12 | "18 / 18" box, adversarial bullets; locker-code chain A1/A2, B1/B2 with crossing cross-DH arrows and Q3/Q4 summary box | Crossing arrows intentional and readable; summary box text fits ✓ |
| 13–14 | Q1/Q2/Q5 cards; benchmark table + log-scale keygen/sign/verify chart | All numbers readable (1.78/5355.20, 3.06/8.25, 3.59/1.05, 96 B/512 B); bars and legend clear ✓ |
| 15–16 | Conclusion + `Questions?` with `Group 8 (ộ i i)`; closing "THANK YOU !" | Diacritics render; no clipping ✓ |

No footer collisions, misaligned boxes, illegible diagrams or density problems observed anywhere.
`find slides -type d -name preview` → no output: **`slides/preview/` is gone**; no preview PNGs remain
in the repository (the only PNGs are the 5 intended files in `slides/images/` and the ignored raw
template assets in `beamer_template_hd/`).

## 3. Script alignment (`presentation_script.md`)

- **1:1 titles:** automated comparison of the first text line of each PDF page against each
  `## Slide N — Title` heading: **16/16 exact matches**, slides 1…16, no extra/missing slide
  section. Slide 1 is `End-to-End Encrypted Chat` with subtitle `Double Ratchet` (spoken cue on
  line 40 confirms). The only other `##` section is `Anticipated Q&A`, which is expected and is
  not presented as a slide.
- **Speaker neutrality:** `grep -E 'Đào|Đinh|Nguyễn|Dao Minh|Dinh Tuan|Nguyen Minh|Speaker|Presenter|Slot'`
  returns only line 11 — *"Slide assignments are intentionally speaker-agnostic."* No member names,
  speaker labels or speaker slots anywhere. `Group 8` appears only as the group identity.
- **Cues vs narration:** 30 italic `*[…]*` bracketed lines sit outside the `>` blockquotes; spoken
  text is exclusively blockquoted. Clearly distinct ✓.
- **Word counts recomputed** from blockquoted narration only (whitespace tokenisation; bracketed
  cues and headings excluded):

  | Slide | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | Total |
  |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
  | Table | 48 | 137 | 128 | 149 | 132 | 143 | 130 | 146 | 141 | 132 | 123 | 140 | 157 | 137 | 93 | 8 | **1944** |
  | Recomputed | 48 | 137 | 128 | 149 | 132 | 143 | 130 | 146 | 141 | 132 | 123 | 140 | 157 | 137 | 93 | 8 | **1944** |

  Every per-slide count and the total match **exactly** (all diffs 0).
- **Timing table:** per-slide `Pace (wpm)` = words ÷ (time in minutes) reproduces every listed
  value within rounding (e.g. 128/0.9167 = 139.6 ≈ 140; 157/1.0833 = 144.9 ≈ 145). Time column
  sums to 835 s = **13:55**. Overall 1944/835 s = 139.7 wpm ≈ stated 140 ✓.
- **Targets:** 13:55 = 13.92 min, inside 13.5–14.5 ✓; under 15:00 ✓. Range check: 130 wpm →
  **14:57**, 140 wpm → **13:53**, 145 wpm → **13:24**, all below the hard limit (see Info-1).
- **Q&A coverage / accuracy:** all requested topics present and technically correct:
  `str(header)` as AAD (incl. `gov_decrypt` using the same representation), fresh `(r, g^r)` per
  message, `MKSKIPPED` DoS/memory (`MAX_SKIP=1000` gap rejection + oldest-first eviction), P-384 vs
  RSA-4096, simultaneous send, empty AD on inner escrow, replay after DH ratchet, production
  canonicalisation, Python key erasure, responder certificate key, government key leak, ten runs
  / heavy tails. Q3 states Alice = 2 / Bob = 1; Q6 states 1.78/3.06/3.59 ms vs 5355.20/8.25/1.05 ms
  and 96 B raw `r‖s` vs 512 B. **No DER-*signature* error:** the script says "raw r and s values"
  and attributes DER to *key import* only, which matches `question6_benchmark.txt` line 8 and
  `Answers.pdf` Table 1 caption.

## 4. Content consistency

- **Slides 12/13/14 vs `Answers.pdf` and `benchmark/question6_benchmark.txt`:** Q3 chain lengths
  (Alice 2, Bob 1; Bob's `m3` and `m5` in distinct chains), Q4 forward secrecy, Q1/Q2/Q5 summaries,
  and all Q6 means/median/variance/signature figures agree exactly with the rebuilt Answers.pdf
  (checked after the parent's update) and the benchmark file. Slide 14's footnote "range 785–14314
  ms" is the correct rounding of 784.88–14313.80.
- **Escrow implementation:** script slide 8 and Q&A match `messenger.py` lines 145–174: fresh
  `generate_eg()` per message, `hmac_to_aes_key(DH(r, gov_pub), gov_encryption_data_str)` with
  `gov_encryption_data_str = "AES-GENERATION"` (`lib.py:30`), empty AD for `c_gov`, full
  `str(header)` AAD for the outer ciphertext. `gov_decrypt` in `test_messenger.py:36` matches the
  quoted call verbatim.
- **`MAX_SKIP`:** `messenger.py:39` = 1000; `:344` rejects `gap > MAX_SKIP` before derivation;
  `:351–353` evicts oldest keys (dict insertion order) when the total cache would overflow.
  Script slide 9, Q&A and README all describe this correctly.
- No wrong claims (e.g. ECDSA DER signature) leak into the slides or script.

## 5. Repo hygiene

| Check | Evidence | Result |
|---|---|---|
| `.gitignore` coverage | Lines 2, 5–6, 10–24, 27–31 cover `beamer_template_hd/`, `.venv/`, `__pycache__/`+`*.py[cod]`, LaTeX artifacts, `slides/preview/`, `preview/`, `*.preview.png`, `scratch_*`, `*.tmp` | ✓ |
| `git check-ignore -v` | `beamer_template_hd/x`, `.venv/x`, `slides/main.aux`, `slides/main.log`, `answers/Answers.log`, `slides/preview/x.py`, `__pycache__/x.pyc`, `scratch_x`, `preview/x.png` each matched an explicit rule | ✓ |
| `git ls-files` | Only `.gitignore`, `.python-version`, `Lab-Double-Ratchet-Chat.md`, `pyproject.toml`, `starter-code.zip` and 5 starter files tracked; no build artifacts or previews tracked | ✓ |
| `git status --short --ignored` | Only `M starter-code/project2/src/messenger.py`; deliverables untracked as expected; ignored: `.venv/`, `answers/Answers.{aux,log}`, `beamer_template_hd/`, `slides/main.{aux,log,nav,out,snm,toc}`, `src/__pycache__/` | ✓ |
| Starter integrity | Unzipped `starter-code.zip` to `/tmp`: `requirements.txt`, `lib.py`, `question_6_code.py`, `tests/test_messenger.py` byte-identical; only `src/messenger.py` differs (300 insertions, 16 deletions) | ✓ |
| Required deliverables | `messenger.py`, `Answers.pdf`, `Members.txt`, `README.md`, `slides/main.pdf`, `presentation_script.md` all present | ✓ |
| `Members.txt` | `Group 8 — ộ i i`; members exactly `Đào Minh Tâm`, `Đinh Tuấn Minh`, `Nguyễn Minh Hoàng` | ✓ |
| README accuracy | Test count 18 (verified by actually running the suite: "All tests passed successfully!", tests 17–18 extra credit); 1,944 words / 13:55 at 140 wpm ✓; 3-page Answers ✓; audit files `audits/` ✓ (this report completes the set); rebuild commands (`pdfLaTeX` twice for Answers, thrice for slides, `cp Answers.pdf ../Answers.pdf`) correct; links resolve; no stale claims | ✓ |
| Scratch outside repo | All renders/recompiles/dumps in `/tmp/gate3-verify/`; no preview images or scratch files in the repo; nothing committed | ✓ |

---

## Informational observations (no fixes required)

- **Info-1 — tight low-end timing margin.** At the bottom of the assessed 130–145 wpm band,
  1,944 words at 130 wpm take **14:57**, only ~3 s inside the 15-minute hard limit. At the stated
  140 wpm the buffer is comfortable (13:53, ~1:07). Optional: add one line to
  `presentation_script.md` advising presenters not to drop below ~132 wpm.
- **Info-2 — README wording.** `README.md:17` calls the deck a "15-minute Beamer presentation";
  the scripted runtime is 13:55 (target 13.5–14.5, hard cap 15). This is accurate as a cap but
  slightly loose as a description; "≈14-minute" would be more precise.
- **Info-3 — benign Underfull.** `slides/main.log:1319`: one `Underfull \hbox (badness 1533)` on the
  AES-256-GCM line (`main.tex:125`, slide 3). Expected microtype effect; no visual defect on the
  rendered slide.
- **Info-4 — cosmetic source comment.** `messenger.py:9` writes the group as `("o i i")` without
  Vietnamese diacritics, while `Members.txt`, slides and script use `ộ i i`. Comment-only; no
  user-facing artifact affected.

## Final verdict

**PASS** — Gate 3 criteria 1–5 all satisfied; no Critical/Major/Minor findings. Report written only
to `audits/gate3-slides-script.md`; no deliverable or source modified; `/tmp` scratch removed.
