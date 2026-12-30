# Presentation Script — End-to-End Encrypted Chat with the Double Ratchet

**Course:** IT4010E — Introduction to Cryptography and Security, SoICT — HUST  
**Group:** 8 (`ộ i i`)  
**Deck:** `slides/main.pdf` (20 pages, 16:9)  
**Spoken narration:** 1,901 words (blockquotes only)  
**Target duration:** 13:55 at about 137 wpm; at 130 wpm the same narration takes 14:37 (hard limit: 15:00)

**How to use this script.** Each section below maps 1:1 to a page of the compiled deck, in PDF
order (cover, Outline, section openers, content, closing). Blockquoted text is spoken narration
and nothing else; bracketed italic lines are delivery cues and are not counted in the word totals.
No page is assigned to a particular group member: anyone in the group can deliver any page. Page
titles below match the text extracted from the compiled PDF; the HUST theme renders the cover
title in upper case.

### Timing summary

| Slide | Title | Time | Words | Pace (wpm) |
|:---:|:---|---:|---:|---:|
| 1 | END-TO-END ENCRYPTED CHAT | 0:18 | 41 | 137 |
| 2 | Outline | 0:08 | 17 | 128 |
| 3 | Threat Model | 0:08 | 16 | 120 |
| 4 | What the chat must guarantee | 0:48 | 111 | 139 |
| 5 | Mandate and constraints | 0:47 | 108 | 138 |
| 6 | Primitives and certificates | 1:03 | 146 | 139 |
| 7 | Session setup to rk0 | 1:00 | 139 | 139 |
| 8 | Double Ratchet | 0:08 | 13 | 98 |
| 9 | Symmetric ratchet: one key per message | 0:55 | 127 | 139 |
| 10 | The DH ratchet step | 0:59 | 136 | 138 |
| 11 | Header, AAD, and AEAD | 0:58 | 134 | 139 |
| 12 | Government escrow: who can read what | 1:01 | 141 | 139 |
| 13 | A first message, end to end | 1:04 | 147 | 138 |
| 14 | Out-of-order and skipped messages | 1:01 | 140 | 138 |
| 15 | Engineering | 0:08 | 15 | 112 |
| 16 | Implementation architecture | 0:48 | 110 | 138 |
| 17 | Sending and receiving, step by step | 1:04 | 147 | 138 |
| 18 | Testing: 18 out of 18 | 0:46 | 105 | 137 |
| 19 | Conclusion | 0:43 | 100 | 140 |
| 20 | THANK YOU ! | 0:08 | 8 | 60 |
| **Total** | | **13:55** | **1901** | **137** |

---

## Slide 1 — END-TO-END ENCRYPTED CHAT

*[Cover slide: title, subtitle "Double Ratchet", and the group identity. Pause, then make eye contact.]*

> Hello, everyone. We are Group 8, and today we present an end-to-end encrypted chat built on the
> Double Ratchet algorithm. In the next fourteen minutes we will cover the threat model, the
> protocol itself, our implementation, and how we tested it.

---

## Slide 2 — Outline

*[Gesture to the three numbered sections.]*

> Three stops: the threat model, the Double Ratchet mechanics, and the engineering and testing of
> our prototype.

---

## Slide 3 — Threat Model

*[Section opener; pause briefly.]*

> Let us start with what the chat must protect, and who we are protecting it from.

---

## Slide 4 — What the chat must guarantee

*[Point to the left column, then the right column, then the red exception.]*

> Four properties. Confidentiality: only Alice and Bob derive message keys, so the network sees
> ciphertext. Forward secrecy: if an attacker steals today's keys, past messages stay hidden,
> because those keys were erased. Break-in recovery, or post-compromise security, says that after
> a compromise, fresh Diffie-Hellman entropy the attacker does not know locks him out again.
> Integrity: changing any header field or ciphertext must make decryption fail.
>
> Our adversary records ciphertexts, can modify, replay or reorder them, and may eventually steal
> a device. Headers and timing are visible, because encryption hides content, not metadata. The
> lab adds one deliberate exception: the government must recover every message key. We do not
> claim traffic-analysis resistance.

---

## Slide 5 — Mandate and constraints

*[Indicate the escrow box first, then the storage and delivery rules.]*

> Every message must carry an encrypted copy of its message key for the government. This is not
> optional, and it means the chat is not end-to-end confidential against the government. Our code
> may use only the primitives in lib.py, with no direct PyCryptodome calls and no hand-written
> algorithms. Every AES-GCM encryption gets a fresh random sixteen-byte IV; reusing a key and
> nonce pair would break GCM. Old keys must be deleted, and per-contact storage must not grow with
> the number of messages. The required part assumes in-order delivery with no loss; the bonus
> adds loss and reordering. These rules are both the security target and the engineering test.

---

## Slide 6 — Primitives and certificates

*[Trace the certificate flow on the right while listing the primitives on the left.]*

> All cryptography goes through lib.py. The CA signs certificates with ECDSA P-384 and SHA-384.
> Identity, ratchet and escrow keys are ECDH, or ElGamal-style, pairs on P-384; their shared
> secrets are thirty-two bytes. HKDF-SHA256 mixes a Diffie-Hellman output with a salt into a root
> key and a chain key. HMAC-SHA256 drives the symmetric ratchet and the escrow key derivation,
> using distinct domain labels. AES-256-GCM encrypts and authenticates with fresh sixteen-byte
> IVs.
>
> For certificates, the CA signs the string form of the certificate, containing the username and
> public key. A client verifies that signature with the CA public key and stores a copy only if
> valid; a bad signature raises exactly "Tampering detected!", and a malformed certificate is
> rejected too. This authenticates the peer's identity key, which is what stops a man-in-the-middle
> from substituting a key. The CA key and the government key are the two trust anchors.

---

## Slide 7 — Session setup to rk0

*[Point to rk0 at the top, then to the initiator and responder boxes.]*

> Session setup starts from the two certificate keys. Each side computes rk0 from its
> certificate private key and the peer's certificate public key, so both get the same value. The
> initiator, the first sender, generates a fresh ratchet pair and does one HKDF step with the
> peer's certificate key, using rk0 as salt, to get the first root key and sending chain. It sends
> with previous-chain length zero; the first message already carries its fresh ratchet public key.
> The responder, the first receiver, uses
> its certificate key pair as its first ratchet pair, and has no sending chain yet. When the first
> message arrives, it derives the receiving chain with its certificate private key and the
> initiator's ratchet key, then generates a fresh pair and its sending chain. That is Signal's
> Section 3.3, adapted to the lab's certificate keys.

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
> overwritten. The receiver mirrors each step on its own receiving chain, deriving the same
> message key. This gives a fresh, unpredictable key per message, and it is the step that
> provides forward secrecy. Because HMAC is one-way, learning the current chain key does not
> reveal earlier message keys. Separate send and receive chains keep the two directions
> independent.

---

## Slide 10 — The DH ratchet step

*[Follow the arrows from rk to rk' to rk'', then the two chain keys.]*

> When a message arrives with a ratchet public key we have not seen, we perform a DH ratchet step.
> First we finish the old receiving chain up to the previous chain length, PN, caching skipped
> message keys. Then two HKDF steps. The first combines our old ratchet private key with the new
> peer public key to give a new root key and the receiving chain. The second generates a fresh
> ratchet key pair, combines it with the peer's public key and the updated root, and gives the
> next root key and our new sending chain. Finally we set PN to the old sent count, reset the
> counters, and drop the old root, chain keys and DH key. That fresh local pair is the entropy a
> stolen old state cannot reproduce, which is what gives break-in recovery.

---

## Slide 11 — Header, AAD, and AEAD

*[Point to the header table, then the three encryption steps, then the AAD warning.]*

> Every message is a header plus a ciphertext and tag. The header has seven fields: the sender's
> current ratchet public key, the message number N, the previous chain length PN, the receiver IV,
> and three escrow fields: a fresh escrow public key, the encrypted message key, and its IV. We
> fill in every header field first, then call AES-256-GCM with the message key, the receiver IV,
> and the string form of the entire header as associated data. That binds the header to the
> ciphertext: any change to dh, a counter, an IV, an escrow field, or an extra field changes the
> authenticated data, so the tag check fails before any plaintext is released. The header is
> visible, but it cannot be modified undetected, and we never reuse a message key or a receiver
> IV.

---

## Slide 12 — Government escrow: who can read what

*[Read the sender formula, then the "Can read" and "Cannot read" columns.]*

> For every message, the sender generates a fresh ephemeral pair r, g^r, computes a shared secret
> with the government's fixed public key, and derives an AES key with the label AES-GENERATION.
> That key encrypts the raw message key under a fresh iv_gov, producing c_gov; the inner
> encryption has empty associated data to match gov_decrypt, while the outer header still
> authenticates all three escrow fields. Fresh per message, the escrow key and IV are never reused.
>
> The receiver already has the message key from the ratchet and ignores c_gov. The government uses
> its private key and v_gov to recover the key and decrypt the payload. Outsiders lack that
> private key. This is a deliberate backdoor: the chat is not end-to-end confidential against the
> government. Because the government's key is fixed, one leak exposes every recorded escrow copy:
> a single point of compromise.

---

## Slide 13 — A first message, end to end

*[Read the Alice column, then the Bob column, then the government line.]*

> Now put the pieces together for the first message. Alice computes rk0 from the two certificate
> keys, generates her first ratchet pair, and derives her first root key and sending chain. She
> derives the message key, builds the escrow copy under a fresh ephemeral pair, and fills the
> header with her ratchet key, N and PN zero, a receiver IV, and the escrow fields. She encrypts
> the plaintext with the message key and the header string as associated data.
>
> Bob computes the same rk0 from the two certificate keys. On the first message he derives the
> same root key and receiving chain from his certificate private key and Alice's ratchet public
> key, generates his fresh ratchet pair and sending chain, then derives the message key, checks
> the tag, and decrypts. The government follows the escrow path, recovers the message key from
> c_gov, and repeats the payload decryption.

---

## Slide 14 — Out-of-order and skipped messages

*[Point to the skipped-key map and the MAX_SKIP bound, then the deep-copy rule.]*

> We also implemented the bonus: messages may arrive late, reordered or lost. If message two
> arrives before messages zero and one, we skip to N equals two and cache their unused keys in
> MKSKIPPED, keyed by remote ratchet key and message number. When an older message arrives, we use
> its key and delete it, so a replay fails.
>
> Before a DH ratchet, we cache keys up to PN so late old-chain messages still decrypt. MAX_SKIP
> equals one thousand bounds a single gap and the total cache. A larger gap is rejected before any
> key derivation; when the cache is full, the oldest keys are evicted in insertion order, and
> those messages simply become too old. Each receive works on a deep copy and commits only after
> GCM succeeds, so a forged message cannot poison the cache or advance the chain.

---

## Slide 15 — Engineering

*[Section opener; shift from protocol to code and validation.]*

> Now the engineering: the client structure, the send and receive flow, and the test results.

---

## Slide 16 — Implementation architecture

*[Point to the state list, then the invariants.]*

> Our implementation changes only messenger.py, and all cryptography goes through lib.py. A
> MessengerClient stores the CA and government keys, its own identity pair, verified certificates,
> and one connection state per peer. The identity pair is created once, when the client generates
> its certificate. A connection state is created on the first send to a peer, or on the first
> message received from one. That state holds the root key, local and remote ratchet keys, both
> chain keys, counters Ns, Nr and PN, and the skipped-key map. Root and ratchet keys are
> overwritten when the DH step advances; no used message key is stored, and state is per peer and
> bounded.

---

## Slide 17 — Sending and receiving, step by step

*[Point to the four send steps, then the four receive steps, then the order warning.]*

> Sending a message has four steps. Derive the message key and the next chain key from the send
> chain. Build the escrow copy with a fresh ephemeral pair and IV. Build the complete header, then
> encrypt with the header string as associated data. Commit the new chain key and increment N; the
> used message key is not stored.
>
> Receiving reverses the process. Validate the header, then work on a deep copy of the connection
> state. Use a cached skipped key. If the header carries a new ratchet key, first skip the old
> chain to PN, run the DH ratchet, then skip to N on the new chain; otherwise skip forward to N on
> the current chain. Derive the message key, decrypt and check the tag, then commit. A consumed
> skipped key is deleted. If anything fails, the copy is discarded, so counters, chains and cache
> stay unchanged.

---

## Slide 18 — Testing: 18 out of 18

*[Pause on 18/18, then gesture to the adversarial checks.]*

> The provided suite passes all eighteen tests: sixteen required plus the two extra-credit tests.
> It covers certificate validation, replay, wrong recipients, multiple peers and simultaneous
> conversations, government decryption, and shuffled messages across DH-ratchet steps; tests
> seventeen and eighteen are the two shuffled-message bonus cases. We also ran independent
> adversarial checks outside the starter tree. Three hundred shuffled messages plus two hundred
> fifty streamed messages kept the skipped cache bounded, peaking at forty-nine and returning to
> zero. A cache-saturation test filled all one thousand entries; the next out-of-order message
> evicted only the oldest key. Tampering with any header field, ciphertext or tag leaves the state
> unchanged.

---

## Slide 19 — Conclusion

*[Summarize the three mechanisms; pause on "Questions?".]*

> To conclude: the symmetric ratchet gives one fresh key per message and forward secrecy; the DH
> ratchet injects new entropy and provides break-in recovery; and AES-256-GCM with the header as
> associated data gives integrity. Our implementation uses only lib.py, keeps per-connection state
> bounded, commits a receive only after authentication, passes all eighteen tests, and supports
> the out-of-order bonus. The honest limits are metadata, the string form of the header, Python's
> inability to zeroize bytes, and no simultaneous-initiation rule. The escrow also leaves the
> fixed government key as a single point of compromise. Thank you. We are happy to take
> questions.

---

## Slide 20 — THANK YOU !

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

**Q: Why two HKDF steps in the DH ratchet step?**
The first step combines the old local private key with the peer's new public key to open the
receiving chain. The second generates a fresh local key pair and combines it with the peer's new
public key to derive the next root and the sending chain. That fresh pair is entropy a stolen old
state does not contain, and it is what restarts break-in recovery.

**Q: What about metadata and traffic analysis?**
The protocol encrypts content and authenticates headers, but the header travels in clear and the
network can see who is talking, when, and how often. The lab does not define metadata privacy,
onion routing, or cover traffic, so we do not claim them.
