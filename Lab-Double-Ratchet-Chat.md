---
title: "Lab: End-to-End Encrypted Chat"
subtitle: "IT4010E — Introduction to Cryptography and Security"
author: "SoICT — Hanoi University of Science and Technology"
date: "Adapted from Project 2 of CS 255 (Winter 2026), Dan Boneh, Stanford University. Rewritten with AI assistance."
lang: en
titlepage: true
titlepage-color: "1F3A68"
titlepage-text-color: "FFFFFF"
titlepage-rule-color: "FFFFFF"
titlepage-rule-height: 2
toc: true
toc-own-page: true
numbersections: true
colorlinks: true
listings: true
code-block-font-size: \small
header-includes:
  - \usepackage{needspace}
  - \usepackage{fvextra}
  - \DefineVerbatimEnvironment{Highlighting}{Verbatim}{breaklines,breakanywhere,commandchars=\\\{\}}
  - \lstset{breaklines=true, breakatwhitespace=false, postbreak=\space}
header-left: "IT4010E — Lab"
header-right: "End-to-End Encrypted Chat"
footer-left: "SoICT — HUST"
---

## Context

In this lab you build a secure chat client with the Double Ratchet algorithm, which is used in Signal and WhatsApp. Alice and Bob change their keys all the time, so one stolen key exposes very little.

Your client must give two properties:

* Forward secrecy: an attacker who steals the current keys cannot read past messages.
* Break-in recovery: after a key theft, the attacker is locked out again once the two parties exchange a new message that he does not intercept.

### Source and starter code {-}

This lab is based on Project 2 of CS 255, *Introduction to Cryptography*, by Dan Boneh at Stanford University. The starter code and the tests are the original ones from that course.

* Original handout: <https://securitylab.github.io/cs255-winter26/hw/proj2.pdf>
* Starter code: <https://cs255.stanford.edu/hw/proj2.zip>
* Double Ratchet specification (Signal): <https://signal.org/docs/specifications/doubleratchet/>

Read Sections 1 to 3 of the Signal specification before you write code.

---

## Background

Each client keeps three kinds of keys for each contact:

| Key | Purpose | When it changes |
|:-----------------|:-------------------------------|:-----------------------------|
| Root key $rk$ | Creates new chain keys | At each DH ratchet step |
| Chain key $ck$ | Creates message keys (one chain to send, one to receive) | At each message |
| Message key $mk$ | Encrypts one message | Used once, then deleted |

### Symmetric ratchet

For each message, the chain key gives a message key and the next chain key:

$$
mk = \mathrm{HMAC}(ck, c_1), \qquad ck' = \mathrm{HMAC}(ck, c_2)
$$

Here $c_1$ and $c_2$ are two different constants. Delete the old $ck$ after this step.

### Diffie-Hellman ratchet

Each client also has a ratchet key pair $(d, g^d)$ and sends the public key $g^d$ in the message header. When Alice receives a new public key $g^{d_B}$ from Bob, she updates the root key:

$$
(rk', ck') = \mathrm{HKDF}(rk, g^{d_A d_B})
$$

She does this twice: first with her old key pair, to get the receiving chain, and then with a new key pair, to get the sending chain.

### Starting a session

The first root key is the Diffie-Hellman secret of the two certificate keys:

$$
rk_0 = g^{s_A s_B}
$$

Here $s_A$ and $s_B$ are the private keys of the two certificates.

The first sender then creates a new ratchet key pair and does one DH ratchet step with the receiver's certificate key. The receiver uses his certificate key pair as his first ratchet key pair (Section 3.3 of the specification).

---

## Your Task

You will:

1. Create and verify certificates
2. Send and receive messages with the Double Ratchet
3. Add a copy of each message key for the government

Write all your code in `messenger.py`. Do not change any other file.

### Required functions

You must implement four methods:

```python
def generate_certificate(self, username):
    """
    Create the initial ElGamal key pair of this client.
    output: a certificate that contains the public key
            and a field named "username"
    """
```

```python
def receive_certificate(self, certificate, signature):
    """
    Verify the signature of the trusted central party.
    Store the certificate if the signature is valid.
    Raise an exception if it is not.
    """
```

```python
def send_message(self, name, message):
    """
    Encrypt a message for the user `name`.
    Start a session first if there is none.
    output: header, ciphertext
    """
```

```python
def receive_message(self, name, message):
    """
    input:  message = [header, ciphertext] from the user `name`
    output: the plaintext
    Start a session first if there is none.
    Raise an exception if the message was changed.
    """
```

### Message header

The header must contain the sender's current ratchet public key and these four fields, with these exact names.

| Field | Content |
|:--------------|:-------------------------------------------------------|
| `receiver_iv` | IV used to encrypt the message |
| `v_gov` | New public key $g^r$, made for this message |
| `c_gov` | Message key $mk$, encrypted for the government |
| `iv_gov` | IV used to compute `c_gov` |

Encrypt the message with AES-GCM under $mk$, and use the header as the authenticated data. A change in the header must then make decryption fail.

### Government access

The government has a fixed public key $g^{d_G}$. It must be able to read every message, but nobody else except the receiver can. For each message, choose a new pair $(r, g^r)$ and compute:

$$
k = \texttt{hmac\_to\_aes\_key}(g^{r d_G}, \texttt{gov\_encryption\_data\_str})
$$

$$
\texttt{c\_gov} = \text{AES-GCM}_k(mk)
$$

Look at `gov_decrypt` in `test_messenger.py` to see how the government decrypts.

### Rules

* Use only the cryptographic functions in `lib.py`. Do not call PyCryptodome directly, and do not write your own primitives.
* Use a new random IV (`gen_random_salt`) for each AES-GCM encryption.
* Use `hmac_to_aes_key` when the output is an AES key, and `hmac_to_hmac_key` when the output is a key for HMAC.
* Delete old keys. The storage for each contact must not grow with the number of messages.
* Ignore the `AD` input in the Signal specification, but always authenticate the header.
* Assume that messages arrive in order and none is lost. If you detect a problem, raise an exception.

---

## Setup and Tests

Python 3.13 is recommended. In the project folder, run:

```text
pip install -r requirements.txt
cd tests
python3 test_messenger.py
```

Your code must pass all the tests for the required part.

### Bonus (optional)

Support messages that are lost, late or out of order (Section 2.6 of the specification). Your client must decrypt a message that arrives early, and later decrypt the messages that were sent before it. Finish the required part first.

---

## Questions

Answer each question in a few sentences.

1. Suppose Alice and Bob do a DH ratchet step only once every ten messages. Is the chat still semantically secure against an eavesdropper who never steals a key? Why?

2. Suppose they never change their DH keys. What happens to forward secrecy and to break-in recovery?

3. Look at this conversation:

    | No. | Sender | Message |
    |:----|:-------|:-------------------------------------------|
    | 1 | Alice | Hi Bob, what is the code of our locker? |
    | 2 | Alice | I need my laptop. |
    | 3 | Bob | The code is 4071. |
    | 4 | Alice | It works, thanks! I deleted your message. |
    | 5 | Bob | Good, see you in class. |

    How long is the longest sending chain of Alice? And of Bob? Explain.

4. Mallory recorded all the ciphertexts. She steals all the keys on Alice's phone just before Alice sends message 4. She still cannot learn the locker code. Which security property is this, and how does the Double Ratchet provide it?

5. Give one reason why the government access in this lab may not work well against criminals. What are its main risks for normal users?

6. Compare ECDSA and RSA signatures: key generation time, signing time, signature length and verification time. You can run `src/question_6_code.py` to measure them.

---

## Deliverables

* `messenger.py`
* `Answers.pdf` with your answers to the questions
* `Members.txt` of your group
