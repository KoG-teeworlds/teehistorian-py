"""Redaction policies: data files, validated, hashed."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import Enum
from importlib import import_module
from pathlib import Path
from typing import Any, Mapping

SCHEMA = 1


class PolicyError(ValueError):
    """The policy file is not valid."""


class Redact(str, Enum):
    """The closed set of classes a placeholder can name."""

    CHAT = "chat"
    WHISPER = "whisper"
    COMMAND_ARGS = "command_args"

    @property
    def placeholder(self) -> str:
        return "[redacted:" + self.value + "]"


class Mode(str, Enum):
    KEEP = "keep"
    REDACT = "redact"


@dataclass(frozen=True)
class Policy:
    """What a derived copy keeps and what it replaces.

    ``commands`` applies to console commands and to chat lines that start
    with ``/``; ``command_overrides`` maps a lower-case command name to a mode.
    """

    id: str
    version: int
    description: str
    chat: Mode
    whisper: Mode
    commands: Mode
    command_overrides: Mapping[str, Mode]
    sha256: str

    def command_mode(self, name: str) -> Mode:
        return self.command_overrides.get(name, self.commands)

    def summary(self) -> dict[str, Any]:
        return {"id": self.id, "version": self.version, "sha256": self.sha256}


_KEYS: frozenset[str] = frozenset(
    {"schema", "id", "version", "description", "chat", "whisper", "commands"}
)
_COMMAND_KEYS: frozenset[str] = frozenset({"default", "keep", "redact"})


def _mode(value: Any, where: str) -> Mode:
    try:
        return Mode(value)
    except ValueError:
        raise PolicyError(f"{where}: expected 'keep' or 'redact', got {value!r}") from None


def _names(value: Any, where: str) -> frozenset[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise PolicyError(f"{where}: expected a list of command names")
    return frozenset(v.lower() for v in value)


def _canonical(document: Mapping[str, Any]) -> bytes:
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def policy_from_dict(document: Any) -> Policy:
    if not isinstance(document, dict):
        raise PolicyError("the policy must be an object")
    unknown = set(document) - _KEYS
    if unknown:
        raise PolicyError("unknown keys: " + ", ".join(sorted(map(str, unknown))))
    if document.get("schema") != SCHEMA:
        raise PolicyError(f"schema must be {SCHEMA}")
    policy_id = document.get("id")
    if not isinstance(policy_id, str) or not policy_id.replace("-", "").replace("_", "").isalnum():
        raise PolicyError("id: expected a short name (letters, digits, - and _)")
    version = document.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise PolicyError("version: expected an integer of at least 1")
    description = document.get("description")
    if not isinstance(description, str) or not description.strip():
        raise PolicyError("description: say what this policy is for")
    for key in ("chat", "whisper", "commands"):
        if key not in document:
            raise PolicyError(f"{key}: missing")

    commands = document["commands"]
    if not isinstance(commands, dict):
        raise PolicyError("commands: expected an object")
    unknown = set(commands) - _COMMAND_KEYS
    if unknown:
        raise PolicyError("commands: unknown keys: " + ", ".join(sorted(map(str, unknown))))
    if "default" not in commands:
        raise PolicyError("commands.default: missing")
    keep = _names(commands.get("keep", []), "commands.keep")
    redact = _names(commands.get("redact", []), "commands.redact")
    both = keep & redact
    if both:
        raise PolicyError("commands: in both keep and redact: " + ", ".join(sorted(both)))
    overrides: dict[str, Mode] = {name: Mode.KEEP for name in keep}
    overrides.update({name: Mode.REDACT for name in redact})

    return Policy(
        id=policy_id,
        version=version,
        description=description.strip(),
        chat=_mode(document["chat"], "chat"),
        whisper=_mode(document["whisper"], "whisper"),
        commands=_mode(commands["default"], "commands.default"),
        command_overrides=overrides,
        sha256=hashlib.sha256(_canonical(document)).hexdigest(),
    )


def load_policy(path: str | Path) -> Policy:
    """Load a policy from JSON, or from YAML when PyYAML is installed."""
    file = Path(path)
    text = file.read_text(encoding="utf-8")
    if file.suffix.lower() in (".yaml", ".yml"):
        try:
            yaml = import_module("yaml")
        except ImportError:
            raise PolicyError(
                "YAML policies need PyYAML: pip install teehistorian-py[yaml]"
            ) from None
        try:
            document = yaml.safe_load(text)
        except yaml.YAMLError as error:
            raise PolicyError(f"{file.name}: not valid YAML: {error}") from None
    else:
        try:
            document = json.loads(text)
        except ValueError as error:
            raise PolicyError(f"{file.name}: not valid JSON: {error}") from None
    return policy_from_dict(document)
