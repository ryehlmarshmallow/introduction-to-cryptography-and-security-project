###############################################################################
# CS 255
# 1/12/25
#
# messenger.py
# ______________
# Please implement the functions below according to the assignment spec
#
# IT4010E -- Group 8 ("o i i") implementation notes:
#   * All cryptographic operations go through lib.py.
#   * Each peer connection owns one Double Ratchet state (Signal spec 3.3).
#   * Out-of-order delivery follows Signal spec 2.6 (Ns/Nr/PN + MKSKIPPED).
###############################################################################
import copy
from dataclasses import dataclass, field

from lib import (
    gen_random_salt,
    generate_eg,
    compute_dh,
    verify_with_ecdsa,
    hmac_to_aes_key,
    hmac_to_hmac_key,
    hkdf,
    encrypt_with_gcm,
    decrypt_with_gcm,
    gov_encryption_data_str
)


# Domain-separation labels for the symmetric KDF chain and the root KDF.
MESSAGE_KEY_INFO = "DoubleRatchet:message-key"
CHAIN_KEY_INFO = "DoubleRatchet:chain-key"
ROOT_KEY_INFO = "DoubleRatchet:root-key"

# Hard upper bound on skipped message keys held for one connection. This caps
# both a single SkipMessageKeys call and the total MKSKIPPED cache so a forged
# counter or a long lossy session cannot grow state without bound.
MAX_SKIP = 1000


@dataclass
class _ConnectionState:
    """Double Ratchet state for one peer (Signal spec Section 3.3)."""

    root_key: bytes
    dhs_private: bytes
    dhs_public: bytes
    dhr_public: bytes | None = None
    send_chain_key: bytes | None = None
    recv_chain_key: bytes | None = None
    ns: int = 0
    nr: int = 0
    pn: int = 0
    # (remote ratchet public key, message number) -> message key
    skipped: dict[tuple[bytes, int], bytes] = field(default_factory=dict)


class MessengerClient:
    def __init__(self, cert_authority_public_key: bytes, gov_public_key: bytes):
        """
        The certificate authority DSA public key is used to
        verify the authenticity and integrity of certificates
        of other users (see handout and receive_certificate)
        """
        self.ca_public_key = cert_authority_public_key
        self.gov_public_key = gov_public_key
        self.conns = {}  # data for each active connection
        self.certs = {}  # certificates of other users

        # This client's own certificate key pair and username. The private
        # part is used to derive rk_0 and as the responder's initial ratchet
        # key pair (Signal spec Section 3.3).
        self._identity = None
        self._own_username = None

    def generate_certificate(self, username: str) -> dict:
        """
        Generate a certificate to be stored with the certificate authority.
        The certificate must contain the field "username".

        Inputs:
            username: str

        Returns:
            certificate: dict
        """
        key_pair = generate_eg()
        self._identity = key_pair
        self._own_username = username
        return {"username": username, "public_key": key_pair["public"]}

    def receive_certificate(self, certificate: dict, signature: bytes) -> None:
        """
        Receive and store another user's certificate.

        Inputs:
            certificate: dict
            signature: bytes

        Returns:
            None
        """
        if not verify_with_ecdsa(self.ca_public_key, str(certificate), signature):
            raise ValueError("Tampering detected!")

        if (
            not isinstance(certificate, dict)
            or not isinstance(certificate.get("username"), str)
            or not isinstance(certificate.get("public_key"), bytes)
        ):
            raise ValueError("Malformed certificate")

        # Copy so later mutation of the caller's dict cannot change what we
        # authenticated and stored.
        self.certs[certificate["username"]] = dict(certificate)

    def send_message(self, name: str, plaintext: str) -> tuple[dict, tuple[bytes, bytes]]:
        """
        Generate the message to be sent to another user.

        Inputs:
            name: str
            plaintext: str

        Returns:
            (header, ciphertext): tuple(dict, tuple(bytes, bytes))
        """
        peer_cert = self._certificate_for(name)
        state = self.conns.get(name)
        if state is None:
            state = self._initiator_state(peer_cert)

        if state.send_chain_key is None:
            raise ValueError("Sending chain is not initialized")

        # Symmetric ratchet step: derive mk and the next ck, then never keep
        # mk. The old chain key is overwritten on commit below.
        mk = hmac_to_aes_key(state.send_chain_key, MESSAGE_KEY_INFO)
        next_chain_key = hmac_to_hmac_key(state.send_chain_key, CHAIN_KEY_INFO)

        message_number = state.ns
        previous_chain_length = state.pn

        # Government escrow: fresh ephemeral (r, g^r) for every message.
        gov_ephemeral = generate_eg()
        gov_shared = compute_dh(gov_ephemeral["private"], self.gov_public_key)
        gov_key = hmac_to_aes_key(gov_shared, gov_encryption_data_str)
        iv_gov = gen_random_salt()
        # Empty authenticated data, matching gov_decrypt in test_messenger.py.
        c_gov = encrypt_with_gcm(gov_key, mk, iv_gov)

        receiver_iv = gen_random_salt()

        # Populate every header field before using str(header) as AAD.
        header = {
            "dh": state.dhs_public,
            "N": message_number,
            "PN": previous_chain_length,
            "receiver_iv": receiver_iv,
            "v_gov": gov_ephemeral["public"],
            "c_gov": c_gov,
            "iv_gov": iv_gov,
        }

        ciphertext = encrypt_with_gcm(
            mk, plaintext, receiver_iv, authenticated_data=str(header)
        )

        # Commit only after encryption succeeded, erasing the old chain key.
        state.send_chain_key = next_chain_key
        state.ns = message_number + 1
        self.conns[name] = state
        return header, ciphertext

    def receive_message(self, name: str, message: tuple[dict, tuple[bytes, bytes]]) -> str:
        """
        Decrypt a message received from another user.

        Inputs:
            name: str
            message: tuple(dict, tuple(bytes, bytes))

        Returns:
            plaintext: str
        """
        peer_cert = self._certificate_for(name)
        header, ciphertext = self._unpack_message(message)
        self._validate_header(header)
        ciphertext = self._validate_ciphertext(ciphertext)

        state = self.conns.get(name)
        if state is None:
            state = self._responder_state(peer_cert)

        # Work on a copy. A tampered message must not advance chains, consume
        # a skipped key, or poison the skipped-key cache before AEAD succeeds.
        candidate = copy.deepcopy(state)
        plaintext = self._decrypt(candidate, header, ciphertext)
        self.conns[name] = candidate
        return plaintext

    # ------------------------------------------------------------------
    # Session setup
    # ------------------------------------------------------------------
    def _certificate_for(self, name: str) -> dict:
        cert = self.certs.get(name)
        if cert is None:
            raise ValueError(f"No valid certificate stored for {name!r}")
        return cert

    def _require_identity(self) -> dict:
        if self._identity is None:
            raise ValueError("Generate a local certificate first")
        return self._identity

    def _initial_root_key(self, peer_cert: dict) -> bytes:
        identity = self._require_identity()
        return compute_dh(identity["private"], peer_cert["public_key"])

    def _initiator_state(self, peer_cert: dict) -> _ConnectionState:
        """First sender: one DH ratchet step with the peer's certificate key."""
        root_key = self._initial_root_key(peer_cert)
        ratchet_pair = generate_eg()
        shared = compute_dh(ratchet_pair["private"], peer_cert["public_key"])
        new_root, sending_chain = hkdf(shared, root_key, ROOT_KEY_INFO)
        return _ConnectionState(
            root_key=new_root,
            dhs_private=ratchet_pair["private"],
            dhs_public=ratchet_pair["public"],
            dhr_public=peer_cert["public_key"],
            send_chain_key=sending_chain,
        )

    def _responder_state(self, peer_cert: dict) -> _ConnectionState:
        """First receiver: its certificate key pair is its first ratchet key."""
        identity = self._require_identity()
        return _ConnectionState(
            root_key=self._initial_root_key(peer_cert),
            dhs_private=identity["private"],
            dhs_public=identity["public"],
        )

    # ------------------------------------------------------------------
    # Message validation
    # ------------------------------------------------------------------
    @staticmethod
    def _unpack_message(message):
        if not isinstance(message, (tuple, list)) or len(message) != 2:
            raise ValueError("Malformed message: expected (header, ciphertext)")
        return message[0], message[1]

    @staticmethod
    def _validate_header(header: dict) -> None:
        if not isinstance(header, dict):
            raise ValueError("Malformed message header")

        required = ("dh", "N", "PN", "receiver_iv", "v_gov", "c_gov", "iv_gov")
        for field_name in required:
            if field_name not in header:
                raise ValueError(f"Malformed message header: missing {field_name!r}")

        for field_name in ("dh", "receiver_iv", "v_gov", "iv_gov"):
            value = header[field_name]
            if not isinstance(value, bytes) or not value:
                raise ValueError(f"Malformed message header: bad {field_name!r}")

        for field_name in ("N", "PN"):
            value = header[field_name]
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError(f"Malformed message header: bad {field_name!r}")

        c_gov = header["c_gov"]
        if (
            not isinstance(c_gov, (tuple, list))
            or len(c_gov) != 2
            or not all(isinstance(part, bytes) for part in c_gov)
        ):
            raise ValueError("Malformed message header: bad 'c_gov'")

    @staticmethod
    def _validate_ciphertext(ciphertext) -> tuple[bytes, bytes]:
        if (
            not isinstance(ciphertext, (tuple, list))
            or len(ciphertext) != 2
            or not all(isinstance(part, bytes) for part in ciphertext)
        ):
            raise ValueError("Malformed ciphertext: expected (ciphertext, tag)")
        return tuple(ciphertext)

    # ------------------------------------------------------------------
    # Double Ratchet decryption (Signal spec Sections 2.6 and 3.3)
    # ------------------------------------------------------------------
    def _decrypt(self, state: _ConnectionState, header: dict, ciphertext: tuple[bytes, bytes]) -> str:
        skipped_key = (header["dh"], header["N"])
        if skipped_key in state.skipped:
            # Delayed message from an older receiving chain. Consume its key
            # only after GCM authentication succeeds (caller discards the
            # candidate on failure, so the key survives a bad ciphertext).
            mk = state.skipped[skipped_key]
            plaintext = decrypt_with_gcm(
                mk, ciphertext, header["receiver_iv"], authenticated_data=str(header)
            )
            del state.skipped[skipped_key]
            return plaintext

        if header["dh"] != state.dhr_public:
            # Finish the old receiving chain up to the sender's previous
            # chain length before turning the DH ratchet.
            self._skip_message_keys(state, header["PN"])
            try:
                self._dh_ratchet(state, header["dh"])
            except ValueError as exc:
                raise ValueError(
                    "Malformed message header: invalid ratchet public key"
                ) from exc

        if header["N"] < state.nr:
            raise ValueError("Message replay detected: message number already consumed")

        self._skip_message_keys(state, header["N"])

        if state.recv_chain_key is None:
            raise ValueError("Receiving chain is not initialized")

        mk = hmac_to_aes_key(state.recv_chain_key, MESSAGE_KEY_INFO)
        state.recv_chain_key = hmac_to_hmac_key(state.recv_chain_key, CHAIN_KEY_INFO)
        state.nr += 1

        return decrypt_with_gcm(
            mk, ciphertext, header["receiver_iv"], authenticated_data=str(header)
        )

    @staticmethod
    def _skip_message_keys(state: _ConnectionState, until: int) -> None:
        if until < state.nr:
            raise ValueError("Invalid message counter: behind the current chain")
        if until == state.nr:
            return
        if state.recv_chain_key is None or state.dhr_public is None:
            raise ValueError("No receiving chain available to skip")

        gap = until - state.nr
        if gap > MAX_SKIP:
            raise ValueError("Too many skipped messages")
        # A single skip burst is bounded by MAX_SKIP above. The total cache is
        # bounded too: when accepting this burst would overflow it, evict the
        # oldest skipped keys (dict insertion order) instead of getting stuck
        # at capacity forever. Those oldest messages simply become too old to
        # decrypt; replay protection is not weakened.
        overflow = len(state.skipped) + gap - MAX_SKIP
        while overflow > 0 and state.skipped:
            state.skipped.pop(next(iter(state.skipped)))
            overflow -= 1

        while state.nr < until:
            mk = hmac_to_aes_key(state.recv_chain_key, MESSAGE_KEY_INFO)
            state.recv_chain_key = hmac_to_hmac_key(state.recv_chain_key, CHAIN_KEY_INFO)
            state.skipped[(state.dhr_public, state.nr)] = mk
            state.nr += 1

    @staticmethod
    def _dh_ratchet(state: _ConnectionState, remote_public_key: bytes) -> None:
        state.pn = state.ns
        state.ns = 0
        state.dhr_public = remote_public_key

        # Receiving chain: old local ratchet key pair + new remote key.
        recv_shared = compute_dh(state.dhs_private, remote_public_key)
        new_root, recv_chain = hkdf(recv_shared, state.root_key, ROOT_KEY_INFO)
        state.root_key = new_root
        state.recv_chain_key = recv_chain
        state.nr = 0

        # Fresh local ratchet key pair and sending chain.
        new_pair = generate_eg()
        send_shared = compute_dh(new_pair["private"], remote_public_key)
        new_root, send_chain = hkdf(send_shared, state.root_key, ROOT_KEY_INFO)
        state.root_key = new_root
        state.send_chain_key = send_chain
        state.dhs_private = new_pair["private"]
        state.dhs_public = new_pair["public"]
