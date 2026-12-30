# Presentation Script — End-to-End Encrypted Chat with the Double Ratchet

**Course:** IT4010E — Introduction to Cryptography and Security, SoICT — HUST  
**Group:** 8 (`ộ i i`)  
**Deck:** `slides/main.pdf` (22 pages, 16:9)  
**Spoken narration:** 1,915 words (blockquotes only)  
**Target duration:** 13:54 at about 138 wpm; at 130 wpm the same narration takes 14:44 (hard limit: 15:00)

**How to use this script.** Each section below maps 1:1 to a page of the compiled deck, in PDF
order (cover, Outline, section openers, content, closing). Blockquoted text is spoken narration
and nothing else; bracketed italic lines are delivery cues and are not counted in the word totals.
No page is assigned to a particular group member: anyone in the group can deliver any page. Page
titles below match the text extracted from the compiled PDF; the HUST theme renders the cover
title in upper case.

### Timing summary

| Slide | Title | Time | Words | Pace (wpm) |
|:---:|:---|---:|---:|---:|
| 1 | END-TO-END ENCRYPTED CHAT | 0:17 | 39 | 138 |
| 2 | Outline | 0:09 | 20 | 133 |
| 3 | Threat Model | 0:08 | 16 | 120 |
| 4 | What the chat must guarantee | 0:45 | 104 | 139 |
| 5 | Mandate and constraints | 0:43 | 100 | 140 |
| 6 | Primitives and certificates | 0:49 | 115 | 141 |
| 7 | Session setup to rk0 | 0:50 | 116 | 139 |
| 8 | Double Ratchet | 0:08 | 13 | 98 |
| 9 | Symmetric ratchet: one key per message | 0:48 | 112 | 140 |
| 10 | The DH ratchet step | 0:51 | 120 | 141 |
| 11 | Header, AAD, and AEAD | 0:49 | 114 | 140 |
| 12 | Government escrow: who can read what | 0:52 | 121 | 140 |
| 13 | Out-of-order and skipped messages | 0:50 | 117 | 140 |
| 14 | Implementation architecture | 0:47 | 110 | 140 |
| 15 | Testing: 18 out of 18 | 0:41 | 95 | 139 |
| 16 | Answers | 0:08 | 10 | 75 |
| 17 | Q3: longest sending chains | 0:45 | 104 | 139 |
| 18 | Q4: forward secrecy at message 4 | 0:48 | 112 | 140 |
| 19 | Q1, Q2, Q5: short answers | 0:55 | 128 | 140 |
| 20 | Q6: ECDSA P-384 vs RSA-4096 | 1:00 | 141 | 141 |
| 21 | Conclusion | 0:43 | 100 | 140 |
| 22 | THANK YOU ! | 0:08 | 8 | 60 |
| **Total** | | **13:54** | **1915** | **138** |

---

## Slide 1 — END-TO-END ENCRYPTED CHAT

*[Cover slide: title, subtitle "Double Ratchet", and the group identity. Pause, then make eye contact.]*

> Hello, everyone. We are Group 8, and today we present an end-to-end encrypted chat built on the
> Double Ratchet algorithm. In the next fourteen minutes we will cover the threat model, the
> protocol, our implementation, and the lab answers.

---

## Slide 2 — Outline

*[Gesture to the three numbered sections.]*

> Here is our route: first the threat model, then the Double Ratchet itself, and finally the lab
> answers and benchmark.

---

## Slide 3 — Threat Model

*[Section opener; pause briefly.]*

> Let us start with what the chat must protect, and who we are protecting it from.

---

## Slide 4 — What the chat must guarantee

*[Point to the left column, then the right column, then the red exception.]*

> End-to-end confidentiality means only Alice and Bob derive message keys; the network sees
> ciphertext. Forward secrecy says that if an attacker steals today's keys, past messages stay
> protected. Break-in recovery, or post-compromise security, says that after a key theft, one
> honest exchange the attacker does not observe locks him out again. Integrity means that changing
> any ciphertext or header field must make decryption fail.
>
> Our adversary records ciphertexts, may modify, replay, or reorder them, and may eventually steal
> a device. Headers and timing are visible; encryption hides content, not metadata. This lab then
> adds a deliberate exception: the government must recover every message key.

---

## Slide 5 — Mandate and constraints

*[Indicate the escrow box first, then the storage and delivery rules.]*

> Every message must carry an encrypted copy of its message key for the government. That is not
> optional, and it means the chat is not end-to-end confidential against the government. Our code
> may use only the primitives in lib.py, with no direct PyCryptodome calls and no hand-written
> algorithms. Every AES-GCM encryption gets a fresh random sixteen-byte IV. Old keys must be
> deleted, and per-contact storage must not grow with the number of messages. The required part
> assumes messages arrive in order with no loss; the bonus adds out-of-order delivery. These rules
> define both the security target and the engineering test.

---

## Slide 6 — Primitives and certificates

*[Trace the certificate flow on the right while listing the primitives on the left.]*

> All cryptography goes through lib.py. The CA signs certificates with ECDSA P-384 and SHA-384.
> Identity, ratchet, and escrow keys are ECDH, or ElGamal-style, pairs on P-384. HKDF-SHA256 mixes
> a Diffie-Hellman output with a salt into a root key and a chain key. HMAC-SHA256 drives the
> symmetric ratchet and the escrow key derivation, with different domain labels. AES-256-GCM
> encrypts and authenticates, and gen_random_salt gives fresh sixteen-byte IVs.
>
> For certificates, the CA signs the string form of the certificate, containing the username and
> public key. A client verifies that signature with the CA public key and stores a copy only if
> valid; otherwise it raises exactly "Tampering detected!". The CA and government keys are the
> trust anchors.

---

## Slide 7 — Session setup to rk0

*[Point to rk0 at the top, then to the initiator and responder boxes.]*

> Session setup starts from the two certificate keys. Each side computes rk0 by Diffie-Hellman
> between its own certificate private key and the peer's certificate public key, so both get the
> same value. The initiator, or first sender, generates a fresh ratchet pair and does one HKDF
> step with the peer's certificate key, using rk0 as salt, to get the first root key and sending
> chain. It sends with previous-chain length zero. The responder, or first receiver, uses its
> certificate key pair as its first ratchet pair. When the first message arrives, it derives the
> receiving chain from rk0, then a fresh pair and its sending chain. That is Signal Section 3.3
> adapted to the lab's keys.

---

## Slide 8 — Double Ratchet

*[Section opener; shift to the protocol mechanics.]*

> Now the protocol itself: two ratchets, three key types, and one message format.

---

## Slide 9 — Symmetric ratchet: one key per message

*[Trace ck0, ck1, ck2 along the top; then the deleted mk nodes below.]*

> Each client keeps three kinds of keys. The root key feeds the DH ratchet. A sending chain key
> and a receiving chain key advance with every message. And each message gets its own message
> key.
>
> The symmetric ratchet derives the message key and the next chain key with HMAC-SHA256 under two
> different labels. It uses the message key once with AES-GCM and deletes it; the old chain key is
> overwritten. This gives a fresh, unpredictable key per message, and it is the step that provides
> forward secrecy. Because HMAC is one-way, learning the current chain key does not reveal earlier
> message keys. Separate send and receive chains keep the two directions independent.

---

## Slide 10 — The DH ratchet step

*[Follow the arrows from rk to rk' to rk'', then the two chain keys.]*

> When a message arrives with a ratchet public key we have not seen, we perform a DH ratchet step.
> First we finish the old receiving chain up to the previous chain length, PN, caching skipped
> message keys. Then two HKDF steps: first our old ratchet private key with the new peer public
> key gives a new root key and the receiving chain; then a fresh ratchet key pair with the peer's
> public key and the updated root gives the next root key and sending chain. Finally we set PN to
> the old sent count, reset the counters, and drop the old root, chain keys, and DH key. That
> fresh DH secret locks out an attacker who stole the previous state.

---

## Slide 11 — Header, AAD, and AEAD

*[Point to the header table, then the three encryption steps, then the AAD warning.]*

> Every message is a header plus a ciphertext and tag. The header has seven fields: the sender's
> current ratchet public key dh, the message number N, the previous chain length PN, the receiver
> IV, and three escrow fields. We fill in every header field first, then call AES-256-GCM with the
> message key, the receiver IV, and the string form of the entire header as associated data. That
> binds the header to the ciphertext. Any change to dh, a counter, an IV, an escrow field, or an
> extra field changes the authenticated data, so verification fails. The header is visible, but it
> cannot be modified undetected. We never reuse a message key or an IV.

---

## Slide 12 — Government escrow: who can read what

*[Read the sender formula, then the "Can read" and "Cannot read" columns.]*

> For every message, the sender generates a fresh ephemeral pair r, g^r, computes a shared secret
> with the government's fixed public key, and derives an AES key with the label AES-GENERATION.
> That key encrypts the raw message key under a fresh iv_gov, producing c_gov. The header carries
> all three escrow fields. The inner encryption has empty associated data to match gov_decrypt,
> while the outer header still authenticates them.
>
> The receiver already has the key from the ratchet and ignores c_gov. The government uses its
> private key and v_gov to recover the key and decrypt the payload. Outsiders lack that private
> key and cannot derive the escrow key. This is a deliberate backdoor: the chat is not end-to-end
> confidential against the government.

---

## Slide 13 — Out-of-order and skipped messages

*[Point to the skipped-key map and the MAX_SKIP bound, then the deep-copy rule.]*

> We also implemented the bonus: messages may arrive late, reordered, or be lost. If message two
> arrives before messages zero and one, we skip to N equals two and cache their unused keys in
> MKSKIPPED, keyed by the remote ratchet key and the message number. When an older message
> arrives, we look up its key, decrypt, and delete it.
>
> Before a DH ratchet, we cache keys up to PN so late old-chain messages still decrypt. MAX_SKIP
> equals one thousand bounds a single gap and the total cache. Larger gaps are rejected before any
> derivation; when the cache is full, the oldest keys are evicted. Each receive works on a deep
> copy and commits only after GCM succeeds.

---

## Slide 14 — Implementation architecture

*[Point to the state list, then the three invariants.]*

> Our implementation changes only messenger.py, and all cryptography goes through lib.py. A
> MessengerClient stores the CA and government keys, its own identity pair, verified certificates,
> and one connection state per peer. That state holds the root key, local and remote ratchet keys,
> both chain keys, counters Ns, Nr and PN, and the skipped-key map.
>
> No used message key is stored, and state is per peer and bounded. Sending derives the message
> key, builds escrow and header, encrypts, then commits the advanced chain. Receiving validates,
> copies the state, checks skipped keys, ratchets or skips as needed, decrypts, and commits only
> on success. Conversations stay isolated, and tampering leaves no side effects.

---

## Slide 15 — Testing: 18 out of 18

*[Pause on 18/18, then gesture to the adversarial checks.]*

> The provided suite passes all eighteen tests: sixteen required plus the two extra-credit tests.
> It covers certificate rejection, replay, wrong recipient, multiple peers and simultaneous
> conversations, government decryption, and shuffled messages across DH-ratchet steps. We also ran
> independent adversarial checks outside the starter tree. Three hundred shuffled messages plus
> two hundred fifty streamed messages kept the skipped cache bounded, peaking at forty-nine and
> returning to zero. A cache-saturation test filled all one thousand entries; the next out-of-order
> message evicted only the oldest key. Tampering with any header field, ciphertext, or tag leaves
> the state unchanged.

---

## Slide 16 — Answers

*[Section opener; shift to the lab questions and measurements.]*

> Finally, the six lab questions and what the benchmark showed.

---

## Slide 17 — Q3: longest sending chains

*[Read table rows 1–5 in order, then state Alice 2 and Bob 1.]*

> Question three asks for the longest sending chain of each party. Messages one and two are both
> sent by Alice before she receives anything, so both carry her initial ratchet key A0: that is
> one chain of length two. Bob receives them, ratchets, and sends message three in his first
> sending chain: length one. Alice then ratchets and sends message four in a new chain, carrying
> A1. Because message four carries a new ratchet key, Bob must ratchet before sending message
> five, so messages three and five are in different sending chains, each of length one. Alice's
> longest chain is two; Bob's is one.

---

## Slide 18 — Q4: forward secrecy at message 4

*[Point to the scenario, then the "Why" and "Property" columns.]*

> The locker-code scenario is question four. Mallory records the ciphertexts and steals every key
> on Alice's phone just before message four. She still cannot read the locker code in message
> three: this is forward secrecy. When Alice received message three she ratcheted: the old root,
> old sending chain and A0 were overwritten, the receiving chain was derived fresh, and that
> message's key was deleted after use. HKDF and HMAC are one-way, so the stolen state cannot
> recompute that key. The certificate key alone is not enough; reaching message three needs the
> erased A0, old root and old chain keys. This says nothing about future messages, which is the
> job of break-in recovery.

---

## Slide 19 — Q1, Q2, Q5: short answers

*[Take Q1, Q2, then Q5, pausing between cards.]*

> Question one: if DH ratchets only every ten messages, the chat is still semantically secure
> against a passive eavesdropper. The symmetric ratchet still gives every message a unique key and
> a fresh IV. Delaying DH only weakens forward secrecy and break-in recovery, because a stolen
> state stays useful longer.
>
> Question two: if the DH keys never change, no fresh entropy enters the root. A stolen static key
> can rebuild rk0 and old keys, so conversation-wide forward secrecy is lost in the strong sense.
> The same key can follow every future chain, so break-in recovery fails.
>
> Question five: the escrow is cooperative; criminals can use another client or omit the fields.
> For ordinary users, the risks are mass surveillance, a single point of compromise, scope creep,
> and chilling effects.

---

## Slide 20 — Q6: ECDSA P-384 vs RSA-4096

*[Point to each table row, then the interpretation bullets.]*

> Question six compares ECDSA P-384 with RSA-4096. We ran the provided benchmark ten times. ECDSA
> key generation averaged 1.78 milliseconds, versus 5355.20 milliseconds for RSA: about three
> thousand times faster. RSA key generation is highly variable, from 784.88 to 14313.80
> milliseconds, because prime search is randomized; its median of 4683.36 milliseconds is a
> better summary. ECDSA signing was faster too: 3.06 versus 8.25 milliseconds. RSA verification
> was faster: 1.05 versus 3.59 milliseconds, because RSA verification uses a small exponent and
> reuses the hash computed during signing, while ECDSA verification does elliptic-curve work, key
> import and hashing. The ECDSA signature is 96 bytes, the
> raw r and s values, versus 512 bytes for RSA, about 5.3 times smaller. So ECDSA wins key
> generation, signing, and bandwidth; RSA wins verification in this measurement. These are
> microbenchmarks on one Python implementation, not universal constants.

---

## Slide 21 — Conclusion

*[Summarize the three mechanisms; pause on "Questions?".]*

> To conclude: the symmetric ratchet gives one fresh key per message and forward secrecy; the DH
> ratchet injects new entropy and provides break-in recovery; and AES-256-GCM with the header as
> associated data gives integrity. Our implementation uses only lib.py, keeps per-connection state
> bounded, passes all eighteen tests, and supports the out-of-order bonus. The honest limits are
> metadata, the string form of the header, Python's inability to zeroize bytes, and no
> simultaneous-initiation rule. Each escrow key is fresh, but the government's fixed key is a
> single point of compromise; the backdoor is systemic. Thank you. We are happy to take questions.

---

## Slide 22 — THANK YOU !

*[Closing slide; leave it up during Q&A.]*

> Thank you. We are ready for your questions.

---

## Anticipated Q&A

*Not counted in the presentation time. These answers are supporting material; use only what the
audience asks for.*

**Q: Why authenticate the entire header as AAD instead of only the ciphertext?**
Every header field is security-critical. `dh` selects the ratchet chain, `N` and `PN` select the
message key and handle skipped messages, `receiver_iv` controls decryption, and the escrow fields
must not be modified. The lab's `gov_decrypt` uses `str(header)` as well, so binding that exact
string is what lets the receiver and the government check the same authenticated representation.
A real transport should serialize the header canonically instead of relying on a Python `dict`
string, because insertion order and `bytes` formatting are not a stable wire format.

**Q: Why use a fresh `(r, g^r)` escrow pair for every message?**
Each message then has its own escrow key and its own `iv_gov`, so one escrow derivation is tied to
one message and cannot be reused across the conversation. It also avoids inventing a public-key
encryption primitive: ephemeral ECDH plus HMAC-SHA256 gives a one-time AES key, and `g^r` travels
in `v_gov`. The government's long-term private key is still fixed, so this is not forward secrecy
against the government; a leak of that key exposes every recorded escrow copy.

**Q: How does `MKSKIPPED` avoid denial of service and unbounded memory?**
A single gap larger than `MAX_SKIP = 1000` is rejected before any key derivation, so a forged
counter cannot force unbounded work. The total cache is also bounded: the 1000-key cache triggers
oldest-first eviction when an acceptable skip would overflow it, so the connection keeps making
progress. Receives work on a deep copy and commit only after GCM succeeds, so a tampered message
cannot fill or consume the cache. A skipped key is deleted when its message is decrypted, so a
second copy fails.

**Q: Why is RSA verification faster than ECDSA verification, and why use ECDSA anyway?**
RSA verification uses the small public exponent, while ECDSA verification performs elliptic-curve
operations and, in this benchmark wrapper, DER key import and hashing. The measured 1.05 ms versus
3.59 ms reflects that. ECDSA still wins key generation by about 3000 times, signing by about 2.7
times, and signature size by about 5.3 times (96 B versus 512 B), which matters for certificates,
mobile devices, and bandwidth. The measurement is one Python implementation on one machine.

**Q: Why is `c_gov` encrypted with empty associated data?**
That matches `gov_decrypt` in the provided tests: it decrypts `c_gov` with `gov_key` and `iv_gov`
and no AAD. The outer message still authenticates `str(header)`, which contains `v_gov`, `c_gov`,
and `iv_gov`, so tampering with any escrow field makes the receiver's GCM check fail. Binding the
escrow fields inside `c_gov` as well would be a reasonable design hardening, but it would change
the format the tests expect.

**Q: What happens if both parties send first at the same time?**
The lab and Signal Section 3.3 assume one side initiates. Our implementation does not add a
simultaneous-initiation handshake: both sides would build initiator states independently, and the
first received message would fail authentication without corrupting state. Supporting immediate
two-way sending is an extra handshake problem outside the lab contract, and we document it as a
limitation rather than pretend it works.

**Q: What stops Mallory from replaying an old message after a DH ratchet?**
The receiver tracks `Nr` for the current receiving chain and rejects a message number below it.
For an older chain, only keys in `MKSKIPPED` are usable, and a successful decryption deletes the
key; a second copy fails. A message that is neither in the cache nor in the current chain cannot
authenticate. Failed attempts discard the candidate state, so replay probing does not advance the
real state either.

**Q: Why does the responder use its certificate key pair as the first ratchet pair?**
The initiator needs an authenticated DH public key from the responder before the responder has
sent anything. The certificate key is already signed by the CA and known to the initiator, so it
can bootstrap the first DH step. The responder then generates a fresh ratchet key pair when it
processes the first message, so the long-term certificate key is only the bootstrap input.

**Q: Does dropping Python references really erase keys?**
No. Overwriting `send_chain_key` or letting a local `mk` go out of scope removes our ability to
use the old value, and the protocol never stores a used message key. But Python `bytes` objects
cannot be securely zeroized, and garbage collection or swapping is outside the lab's threat model.
A hardened implementation would use a memory-safe zeroizing container and a runtime that supports
locking and erasing secrets.

**Q: Why are ten runs enough, and what about the RSA key-generation mean?**
RSA-4096 key generation is heavy-tailed because prime search is randomized; the ten runs ranged
from 784.88 ms to 14313.80 ms with a median of 4683.36 ms and a mean of 5355.20 ms. A single run
would be misleading. Ten runs give a clear order-of-magnitude comparison for ECDSA and for
signing and verification, while RSA key generation should be read through its median and range.
These are microbenchmarks of the provided script, not a portable performance guarantee.

**Q: What about metadata and traffic analysis?**
The protocol encrypts content and authenticates headers, but the header travels in clear and the
network can see who is talking, when, and how often. The lab does not define metadata privacy,
onion routing, or cover traffic, so we do not claim them.
