"""Translate authored Weave to plain text and retain what the target cannot say."""
from hashlib import sha256
import json
import re

from . import broadside

SCHEMA = "static-os.weave-companion/v0"
MAX_PACKET = 65_536
ROLE = re.compile(broadside.LABEL)
PACKET_KEYS = {"schema", "projection", "companion"}
COMPANION_KEYS = {"title", "roles", "projection_sha256", "line_count",
                  "not_in_plain_text", "execution_permitted"}
LOSSES = ["title", "authored_lane_names_and_assignments"]


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def encode(packet):
    data = (json.dumps(packet, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    if len(data) > MAX_PACKET:
        raise ValueError("WEAVE_PACKET_EXCEEDS_CARRIER_BUDGET")
    return data


def safe_line(text):
    return (isinstance(text, str) and 1 <= len(text) <= 512 and text.strip() == text
            and text.isprintable())


def project(source):
    woven = broadside.expand(broadside.read(source))
    projection = "\n".join(woven.lines) + "\n"
    if not safe_line(woven.title) or not all(map(safe_line, woven.lines)):
        raise ValueError("USE_NONEMPTY_PRINTABLE_TEXT_WITHOUT_EDGE_SPACES")
    packet = {"schema": SCHEMA, "projection": projection, "companion": {
        "title": woven.title,
        "roles": list(woven.lanes),
        "projection_sha256": digest(projection),
        "line_count": len(woven.lines),
        "not_in_plain_text": list(LOSSES),
        "execution_permitted": False,
    }}
    encode(packet)
    return packet


def restore(packet):
    if not isinstance(packet, dict) or set(packet) != PACKET_KEYS or packet["schema"] != SCHEMA:
        raise ValueError("EXACT_WEAVE_PACKET_REQUIRED")
    complement = packet["companion"]
    if not isinstance(complement, dict) or set(complement) != COMPANION_KEYS:
        raise ValueError("EXACT_WEAVE_COMPANION_REQUIRED")
    if complement["execution_permitted"] is not False:
        raise ValueError("NO_AUTHORITY_TO_EXECUTE_WEAVE")
    roles = complement["roles"]
    if (not isinstance(roles, list) or not 2 <= len(roles) <= 8
            or any(not isinstance(role, str) or not ROLE.fullmatch(role) for role in roles)
            or len(set(roles)) != len(roles) or not safe_line(complement["title"])
            or complement["not_in_plain_text"] != LOSSES):
        raise ValueError("INVALID_ROLE_OR_TITLE_METADATA")
    plain = packet["projection"]
    if (not isinstance(plain, str) or not plain.endswith("\n")
            or digest(plain) != complement["projection_sha256"]):
        raise ValueError("PROJECTION_MISMATCH")
    encode(packet)
    tracks = broadside.inspect(plain, len(roles))
    count = len(tracks["straight"])
    if (type(complement["line_count"]) is not int or complement["line_count"] != count
            or count % len(roles) != 0 or not all(map(safe_line, tracks["straight"]))):
        raise ValueError("INCOMPLETE_WEAVE_ROUND")
    text = ["title " + complement["title"], "lanes " + " ".join(roles)]
    for role, lane in zip(roles, tracks["lanes"], strict=True):
        text.extend(role + ": " + line for line in lane["lines"])
    result = "\n".join(text) + "\n"
    if project(result) != packet:
        raise ValueError("WEAVE_RECONSTRUCTION_MISMATCH")
    return result
