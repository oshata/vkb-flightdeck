"""Linux port of the VKB device protocol.

Every constant and loop shape here is traceable to docs/protocol_spec.md;
section references are quoted in the docstrings.
"""
from .config import Config, parse_block_mask
from .frame import (Header, MARKER_REPLY, MARKER_REQUEST,
                    PARTIAL_ACK_PAIR, PARTIAL_ACK_PAIR_CLASSIC,
                    PARTIAL_ACK_PAIR_NG, PARTIAL_FORCE_VK_ALT,
                    PARTIAL_FORCE_VK_CONTROL, PARTIAL_FORCE_VKS,
                    PARTIAL_PARAM_CLASSIC, PARTIAL_PARAM_NG,
                    PARTIAL_SHIFT_VKS, pack_hdr, parse_hdr)
from .hid_link import HidLink
from .mock import MockLink, ramp
from .block_io import (ERR_PARTIAL_FAULT, MASK_BITS_CLASSIC, MASK_BITS_NG,
                       PARTIAL_DISABLED, PARTIAL_FAULT,
                       PARTIAL_NO_OP, PARTIAL_OK, PARTIAL_SECTIONS_GLOBAL,
                       PARTIAL_SECTIONS_PROFILE, PartialOutcome, TransferError,
                       block_indices, block_read, block_write,
                       effective_partial_mask, partial_ack_ok,
                       partial_sections, partial_sections_global,
                       partial_write_report, send_partial_mask)
from .short_cmd import short_cmd

__all__ = [
    "Config", "parse_block_mask", "Header", "pack_hdr", "parse_hdr",
    "MARKER_REQUEST", "MARKER_REPLY", "PARTIAL_PARAM_CLASSIC", "PARTIAL_PARAM_NG",
    "PARTIAL_ACK_PAIR", "PARTIAL_ACK_PAIR_CLASSIC", "PARTIAL_ACK_PAIR_NG",
    "HidLink", "MockLink", "ramp", "block_read",
    "block_write", "TransferError", "short_cmd", "effective_partial_mask",
    "block_indices", "partial_write_report", "partial_ack_ok",
    "send_partial_mask", "PartialOutcome",
    "PARTIAL_OK", "PARTIAL_FAULT", "PARTIAL_NO_OP", "PARTIAL_DISABLED",
    "ERR_PARTIAL_FAULT", "PARTIAL_SECTIONS_PROFILE", "PARTIAL_SECTIONS_GLOBAL",
    "MASK_BITS_CLASSIC", "MASK_BITS_NG",
    "PARTIAL_FORCE_VKS", "PARTIAL_FORCE_VK_ALT", "PARTIAL_FORCE_VK_CONTROL",
    "PARTIAL_SHIFT_VKS",
    "partial_sections", "partial_sections_global",
]
