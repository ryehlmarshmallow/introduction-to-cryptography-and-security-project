# Presentation Script — End-to-End Encrypted Chat with the Double Ratchet

**Course:** IT4010E — Introduction to Cryptography and Security, SoICT — HUST  
**Group:** 8 (`ộ i i`)  
**Deck:** `slides/main.pdf` (16 slides)  
**Target duration:** 13.5–14.5 minutes (hard limit: 15 minutes)  
**Speaking pace:** approximately 140 words per minute

> **How to use this script.** Each section below maps 1:1 to a slide in the compiled deck. The
> blockquoted text is the spoken narration; bracketed lines in italics are delivery cues and are
> not counted in the word totals. Slide assignments are intentionally speaker-agnostic. The
> timings assume a steady 140 wpm pace, with a built-in buffer below the 15-minute limit.

## Timing summary

| Slide | Title | Time | Words | Pace (wpm) |
|:---:|:---|---:|---:|---:|
| 1 | End-to-End Encrypted Chat | 0:20 | 48 | 144 |
| 2 | Problem & Threat Model | 1:00 | 137 | 137 |
| 3 | Cryptographic Building Blocks & PKI | 0:55 | 128 | 140 |
| 4 | Session Setup: From Certificates to rk0 | 1:05 | 149 | 138 |
| 5 | The Double Ratchet in Motion | 0:55 | 132 | 144 |
| 6 | A DH Ratchet Step, Key by Key | 1:00 | 143 | 143 |
| 7 | Message Format, AEAD & AAD | 0:55 | 130 | 142 |
| 8 | Government Key Escrow: Who Can Read What? | 1:05 | 146 | 135 |
| 9 | Out-of-Order & Skipped Messages (bonus) | 1:00 | 141 | 141 |
| 10 | Implementation Architecture | 0:55 | 132 | 144 |
| 11 | Testing & Verification | 0:55 | 123 | 134 |
| 12 | Locker Code: Chain Lengths & Forward Secrecy | 1:00 | 140 | 140 |
| 13 | Short Answers: DH Cadence & the Escrow Backdoor | 1:05 | 157 | 145 |
| 14 | ECDSA P-384 vs RSA-4096: Measurements | 1:00 | 137 | 137 |
| 15 | Conclusion & Q&A | 0:40 | 93 | 140 |
| 16 | THANK YOU ! | 0:05 | 8 | 96 |
| **Total** | | **13:55** | **1944** | **140** |

---

## Slide 1 — End-to-End Encrypted Chat

*[Open on the title slide (subtitle: "Double Ratchet"). Pause briefly, then make eye contact.]*

> Good morning, everyone. We are Group 8, and today we present our implementation of an
> end-to-end encrypted chat using the Double Ratchet algorithm. In the next fourteen minutes we
> will cover the threat model, the protocol mechanics, our engineering choices, and what the
> measurements and lab questions reveal.

*[Transition: advance to slide 2.]*

---

## Slide 2 — Problem & Threat Model

> Let us start with what the chat must guarantee. End-to-end confidentiality means only the two
> participants derive message keys; the network never sees plaintext. Forward secrecy says that
> if an attacker steals today's keys, past messages stay protected. Break-in recovery, or
> post-compromise security, says that after a compromise, one honest exchange that the attacker
> does not observe locks the attacker out again. We also need integrity: changing any header
> field or ciphertext must make decryption fail.
>
> Our adversary records ciphertexts, may modify or reorder them, and may eventually steal a
> device. Headers and timing are visible as well; encryption protects content, not metadata. On
> top of that, this lab adds a deliberate exception: the government must be able to
> recover every message key. The design combines a per-message symmetric ratchet, a DH ratchet,
> authenticated encryption, and escrow.

*[Point to the two columns, then to the red "government key escrow" bullet.]*

*[Transition: advance to slide 3.]*

---

## Slide 3 — Cryptographic Building Blocks & PKI

> All cryptography comes from `lib.py`. The certificate authority signs each certificate with
> ECDSA over P-384 and SHA-384. Each client also has an ECDH, or ElGamal-style, key pair on
> P-384 for Diffie–Hellman. HKDF-SHA256 mixes Diffie–Hellman outputs into root keys, and
> HMAC-SHA256 drives the symmetric chains with two different constants: one for the message key
> and one for the next chain key. AES-256-GCM encrypts messages and authenticates the header as
> associated data, and `gen_random_salt` gives fresh 16-byte IVs for every encryption.
>
> For certificates, the flow is simple. The CA signs the string form of the certificate, which
> contains the username and the public key. A peer verifies that signature with the CA public
> key and only then stores the certificate. If the signature is invalid, we raise exactly
> "Tampering detected!".

*[Trace the certificate flow from left to right with a hand or pointer.]*

*[Transition: advance to slide 4.]*

---

## Slide 4 — Session Setup: From Certificates to rk0

> Now the session setup. Both sides know each other's certificate public keys from the PKI.
> Each client computes the initial root key rk0 by Diffie–Hellman between its own certificate
> private key and the peer's certificate public key. Because Diffie–Hellman is symmetric, both
> sides get the same rk0.
>
> The first sender, the initiator, generates a fresh ratchet key pair, call it a with public
> g^a, and performs one DH ratchet step with the peer's certificate key. HKDF of rk0 and
> g^(a s_B) gives the first root key and the first sending chain. The first receiver, the
> responder, uses its certificate key pair as its initial ratchet pair. When it receives g^a, it
> runs the same DH computation to obtain the matching receiving chain, then generates a fresh
> pair for its own sending chain. That matches Signal Section 3.3: the two sides mirror each
> other, though only the initiator starts fresh.

*[Point to rk0 at the top, then to the initiator and responder boxes.]*

*[Transition: advance to slide 5.]*

---

## Slide 5 — The Double Ratchet in Motion

> Here is the whole protocol on one slide. The top line is the root chain. Every time a new
> Diffie–Hellman output is available, HKDF combines it with the current root key and produces a
> new root key plus a fresh chain key. Below are the two symmetric chains: the sending chain and
> the receiving chain. Each step applies HMAC with constant c1 to produce a message key, and
> HMAC with c2 to advance the chain key. The message key is used exactly once with AES-256-GCM
> and then deleted; the old chain key is overwritten.
>
> The crucial idea is the double feedback. The symmetric ratchet gives a fresh key per message,
> which provides forward secrecy. The DH ratchet injects new entropy that the attacker does not
> know, which is what allows break-in recovery.

*[Trace the root chain across the top, then sweep down to the send and receive chains.]*

*[Transition: advance to slide 6.]*

---

## Slide 6 — A DH Ratchet Step, Key by Key

> Let us slow down on what happens when a message arrives with a new ratchet public key. First,
> we finish the old receiving chain up to the sender's previous chain length, PN, caching any
> skipped message keys. Then we do two asymmetric steps.
>
> Step one opens a receiving chain using our old ratchet private key and the new peer public
> key. HKDF gives a new root and a receiving chain key. Step two generates a brand-new local
> ratchet key pair and performs another HKDF with the new root, giving the next root and a new
> sending chain. Finally, the old root key, old DH private key, old chain keys, and used message
> keys are dropped; only the new ratchet public key appears in the next header. An
> attacker who stole the previous state now faces a fresh DH secret that it cannot compute.

*[Point to boxes 1–4 in order; emphasise "fresh" and "dropped".]*

*[Transition: advance to slide 7.]*

---

## Slide 7 — Message Format, AEAD & AAD

> Every message is a header plus a ciphertext and tag. The header carries the sender's current
> ratchet public key dh, message number N, previous chain length PN, the receiver IV, and three
> escrow fields: the ephemeral government public key v_gov, the encrypted message key c_gov, and
> iv_gov.
>
> The important security detail is ordering. We fill in every header field first, then call
> AES-GCM with the message key, the receiver IV, and the string form of the entire header as
> associated data. That binds the header to the ciphertext. Any change to dh, a counter, an IV,
> or an escrow field changes the authenticated data, so verification fails. We never reuse a
> message key or an IV, so GCM's nonce requirement holds. The header is visible, but
> authentication prevents undetected changes.

*[Point to the header box, then the arrow into "AAD = str(header)".]*

*[Transition: advance to slide 8.]*

---

## Slide 8 — Government Key Escrow: Who Can Read What?

> Now government access, which is the unusual requirement in this lab. For every single message,
> the sender generates a fresh ephemeral pair (r, g^r). It computes a shared secret between r and
> the government's fixed public key, and runs HMAC with the fixed label "AES-GENERATION" to get
> an AES key. That key encrypts the raw message key under a fresh iv_gov, producing c_gov, with
> empty associated data, matching the provided `gov_decrypt`.
>
> The header carries all three escrow fields. The receiver already has the message key from the
> ratchet, so it ignores c_gov. The government uses its private key and v_gov to recover the
> message key, then decrypts the payload. Anyone else lacks the government private key and
> cannot derive the escrow key. Of course, this intentionally breaks end-to-end confidentiality
> against the government. An outsider would need either the government's private key or the
> message key itself.

*[Walk across the top boxes; then indicate the three "who can read" cards.]*

*[Transition: advance to slide 9.]*

---

## Slide 9 — Out-of-Order & Skipped Messages (bonus)

> The required lab assumes messages arrive in order, but we implemented the bonus: full
> out-of-order handling. Suppose messages m0, m1, m2, m3 are sent and m2 arrives first. We skip
> forward to N = 2, storing the unused message keys for m0 and m1 in a cache called MKSKIPPED,
> keyed by the ratchet public key and message number. Later, when m0 and m1 arrive, we find
> their keys and decrypt.
>
> The previous-chain counter PN matters across a DH ratchet: before switching to a new chain,
> we cache any keys up to PN, so old-chain messages that arrive late still decrypt. To avoid
> denial of service, MAX_SKIP = 1000 caps a single skip and the total cache; at capacity the
> oldest keys are evicted. Skipped keys are deleted on use, so replaying them fails, and any
> receive is transactional: tampering changes nothing.

*[Point to the m2 arrival arrow and the two cache boxes; then to the bullets on the right.]*

*[Transition: advance to slide 10.]*

---

## Slide 10 — Implementation Architecture

> The implementation is deliberately small. Each connection is one state object with ten fields:
> the root key, our two ratchet keys, the peer's ratchet key, sending and receiving chain keys,
> counters Ns, Nr, and PN, and the skipped-key map. The client also keeps its own identity key
> pair, verified certificates, and one connection per peer.
> Each connection is fully isolated, so several simultaneous conversations do not share ratchet
> state or keys.
>
> On send, we derive the message key, build escrow, build the complete header, encrypt, and only
> then commit the advanced chain and counter. On receive, we validate, work on a deep copy,
> check skipped keys first, ratchet if dh is new, skip to N, decrypt, and commit only if GCM
> succeeds. Only `lib.py` is used; there are no direct PyCryptodome calls.

*[Point to the left-hand state table, then the right-hand design choices.]*

*[Transition: advance to slide 11.]*

---

## Slide 11 — Testing & Verification

> We verified two layers. The provided suite passes all 18 tests, including the two extra-credit
> tests, and it also exercises government decryption and multiple simultaneous conversations.
> We then wrote an independent adversarial suite outside the starter tree. It covered
> true shuffling, such as sending one, two, three and receiving three, one, two; multi-step
> DH-ratchet shuffling and lost messages; replay of normal and skipped messages; tampering with
> every header field, ciphertext, and tag; and state growth.
>
> We also ran 300 shuffled messages plus 250 streamed messages, with the skipped cache returning
> to zero, and a cache-saturation test with over a thousand messages confirming bounded state
> and eviction. A randomized 815-message fuzz run with shuffled delivery also passed, and
> tampered messages leave state byte-for-byte unchanged.

*[Pause on the "18 / 18" box, then gesture to the adversarial bullets.]*

*[Transition: advance to slide 12.]*

---

## Slide 12 — Locker Code: Chain Lengths & Forward Secrecy

> Now the locker-code question. Alice sends messages 1 and 2 before receiving anything from
> Bob, so both are in her initial sending chain: length 2. Bob receives them, ratchets, and
> sends message 3 in his first sending chain: length 1. Alice receives message 3, ratchets, and
> sends message 4 in a new chain. Message 4 carries Alice's new key, so Bob ratchets before
> message 5; Bob's messages 3 and 5 are therefore in different chains, each of length 1.
> Alice's longest chain is 2 and Bob's is 1.
>
> For question 4, Mallory steals everything on Alice's phone just before message 4, but she still
> cannot read the locker code in message 3. That is forward secrecy. Alice deleted mk3 and the
> old chain, root, and DH keys when she ratcheted, and one-way functions prevent recovering
> them. The code stays secret.

*[Trace the Alice and Bob boxes from top-left to bottom-right; point out the crossing arrows.]*

*[Transition: advance to slide 13.]*

---

## Slide 13 — Short Answers: DH Cadence & the Escrow Backdoor

> Two more short answers. First, what if the DH ratchet only runs every ten messages? The chat
> is still semantically secure against a passive eavesdropper. The symmetric ratchet still gives
> every message a unique, unpredictable key, so ciphertexts look independent. Delaying DH only
> slows forward secrecy and break-in recovery, because a stolen state stays useful longer.
>
> If the DH keys never change, both properties fail. The same static DH secret
> keeps feeding the root, so a stolen static private key can reconstruct the initial root and old
> keys; forward secrecy is gone. And because no fresh DH secret is ever injected, an attacker
> who has the current keys can follow the chain forever; break-in recovery is gone too.
>
> Finally, the government backdoor does not stop criminals: they can use another app, their own
> client, or omit the escrow fields. For ordinary users, the risks are mass surveillance, a
> single point of compromise, scope creep, and chilling effects.

*[Point to Q1, Q2, then Q5 cards as each is discussed.]*

*[Transition: advance to slide 14.]*

---

## Slide 14 — ECDSA P-384 vs RSA-4096: Measurements

> Question 6 compares ECDSA P-384 with RSA-4096. We ran the provided benchmark ten times. ECDSA
> key generation averaged 1.78 milliseconds, versus about 5.36 seconds for RSA: roughly three
> thousand times faster. RSA key generation also varied enormously, from about 0.8 to 14.3
> seconds, because prime search is randomized, so the median is a better summary than the mean.
> ECDSA signing was faster too: 3.06 versus 8.25 milliseconds. RSA verification was faster: 1.05
> versus 3.59 milliseconds, because RSA verification uses a small public exponent, while ECDSA
> verification still does elliptic-curve scalar multiplications and key import. Finally, the
> ECDSA signature is 96 bytes, the raw r and s values, versus 512 bytes for RSA, about 5.3 times
> smaller. So ECDSA wins key generation, signing, and bandwidth; RSA wins verification in this
> Python measurement. These are microbenchmarks, not universal constants.

*[Point to the table rows, then sweep the log-scale bars for keygen, sign, and verify.]*

*[Transition: advance to slide 15.]*

---

## Slide 15 — Conclusion & Q&A

> To conclude: the symmetric ratchet gives one fresh AES-GCM key per message and forward
> secrecy; the DH ratchet plus a bounded skipped-key cache gives break-in recovery, integrity,
> and tolerance of loss and reordering; and the government escrow is cryptographically isolated
> per message, but it remains a real limitation of end-to-end encryption. Our implementation
> passes all tests, respects the starter constraints, and keeps state bounded.
>
> The key lesson is that forward secrecy comes from deleting old keys, while break-in recovery
> comes from injecting fresh Diffie–Hellman entropy.
>
> Thank you for your attention. We welcome questions.

*[Advance to the closing slide after the conclusion or once questions begin.]*

---

## Slide 16 — THANK YOU !

*[Closing slide; display after the conclusion or during Q&A.]*

> Thank you. We are ready for your questions.

---

## Anticipated Q&A

**Q: Why bind the entire header as AAD rather than only the ciphertext?**
Because the header fields are security-critical: the ratchet public key determines the next root
key, `N` and `PN` determine which message key and chain are used, `receiver_iv` directly affects
decryption, and the escrow fields must not be modifiable. Using `str(header)` as GCM associated
data means any change to any header field causes authentication to fail. The lab's `gov_decrypt`
uses the same representation, so binding the header is also what lets the government verify that
the header it sees is the one the sender authenticated.

**Q: Why does the government escrow use a fresh `(r, g^r)` for every message instead of a fixed key?**
The ephemeral pair gives each message its own escrow key and independent AES-GCM input. Reusing
one escrow key across messages would risk nonce/key reuse and would make one compromise or
derivation affect many messages. It also avoids needing a public-key encryption primitive:
ephemeral ECDH plus HMAC-SHA256 derives a one-time AES key, and `g^r` travels in `v_gov`. The
government still has a fixed long-term private key, so this is not forward secrecy against the
government; fresh per-message escrow limits the blast radius of an ephemeral secret and keeps
the construction clean. The cost is one extra ephemeral key pair and one DH per message.

**Q: How does `MKSKIPPED` handle denial of service and memory growth?**
A single skip gap greater than `MAX_SKIP = 1000` is rejected before any key derivation, so a
forged counter cannot make the receiver compute unbounded keys. The total cache is also bounded:
when an acceptable skip would overflow it, the oldest skipped keys are evicted in insertion
order, preserving liveness while keeping memory constant. Receives operate on a deep copy and
commit only after GCM succeeds, so a tampered message cannot fill, consume, or corrupt the cache.
Keys are deleted once their message is decrypted, so a replay of a previously skipped message
fails.

**Q: Why is RSA verification faster than ECDSA verification, and why use ECDSA anyway?**
The benchmark's RSA verification uses a small public exponent, so it mostly performs a fast
modular exponentiation; RSA signing uses the private exponent and is slower. ECDSA signing and
verification both involve P-384 scalar multiplication, and the `lib.py` helpers also pay for DER
key import and hashing on every call. Even so, ECDSA is dramatically faster for key generation,
faster for signing in this measurement, and 5.3 times more compact (96 B vs 512 B). That matters
for certificates, mobile devices, and bandwidth; RSA's verification advantage is useful in
verify-heavy systems, but its key generation is very slow and variable.

**Q: Is the chat still secure if both users press "send" at the same time?**
The lab and Signal Section 3.3 assume one side initiates first. Our implementation does not
define simultaneous initiation: both sides would create initiator states independently, and the
first received message would fail authentication cleanly without corrupting state. Supporting
immediate sending from both sides is an additional handshake problem outside this lab's contract
and is documented as a limitation rather than silently accepted.

**Q: Why does the government escrow encryption use empty associated data?**
That matches the assignment's `gov_decrypt` helper, which calls `decrypt_with_gcm(gov_key,
header["c_gov"], header["iv_gov"], decode_bytes=False)` with no AAD. The outer message
encryption still authenticates the header, including `v_gov`, `c_gov`, and `iv_gov`, so
tampering with escrow fields makes the receiver's GCM check fail. If the format were designed
from scratch, one could additionally bind the escrow fields to `c_gov` at the inner layer.

**Q: What stops Mallory from replaying an old message after a DH ratchet?**
The receiver keeps `Nr` for the current receiving chain and caches only keys for messages it has
not yet seen. A message number below `Nr` is rejected as a replay. If the message belongs to an
older chain and its key was already consumed, the skipped-cache lookup fails and the old ratchet
path cannot authenticate the ciphertext; the attempted state change is discarded. If its key is
still cached, the first successful decryption deletes it, so a second copy fails.

**Q: Why is `str(header)` acceptable here, and what would change in production?**
The starter harness passes Python dictionaries directly, and `gov_decrypt` itself calls
`str(header)`, so the lab's contract is to authenticate that exact string. In a real system,
Python's `dict` representation and insertion order are not a stable transport encoding, and
`bytes` would not survive JSON unchanged. Production code should serialize headers canonically
(fixed field order or length-prefixed encoding) before using them as AAD or for signatures.

**Q: Does deleting keys in Python guarantee they are erased from memory?**
No. Dropping references removes our ability to use the old keys and lets the garbage collector
reclaim them, but pure Python does not guarantee secure zeroization of immutable `bytes`.
Within the protocol, old chain keys are overwritten and used message keys are not stored; memory
forensics or a swapped-out process is outside the lab's threat model. A hardened implementation
would use a memory-safe zeroizing container and a runtime that supports locking/erasing secrets.

**Q: Why does the responder use its certificate key pair as the first ratchet pair?**
The initiator needs a DH public key it can authenticate before the responder has sent anything.
The certificate key fills that role: it is already signed by the CA and known to the initiator.
The responder then immediately generates a fresh ratchet key pair after receiving the first
message, so the long-term certificate key is only the bootstrap DH input, not the ongoing
ratchet key.

**Q: What if the government private key leaks?**
Because the same fixed government public key encrypts every escrow copy, anyone who obtains the
government private key can decrypt all recorded `c_gov` values and recover every message key
and plaintext from the recorded traffic. That is one of the main systemic risks of the escrow
design: it creates a single high-value point of compromise and turns recorded ciphertexts into a
long-term liability for ordinary users.

**Q: Why ten runs, and are the timings statistically meaningful?**
RSA-4096 key generation is heavy-tailed because prime search is randomized, so a single run can
be misleading. Ten runs give a stable picture for ECDSA and signing/verification, while RSA
keygen is summarized with mean, median, standard deviation, and min–max. These are
microbenchmarks of the provided Python script on one machine, not a portable performance
guarantee; the comparison highlights orders of magnitude and relative trade-offs.
