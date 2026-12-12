---
title: Raw recordings and redacted copies
summary: The raw teehistorian is the immutable master for the anticheat; every other use gets a derived, redacted copy made by a deterministic, versioned function.
audience: developer
status: partial
---

# Raw recordings and redacted copies

Owner decisions (2026-12-12): recordings are kept forever and store everything raw (kog-2.0-server #420: both chat protocols, whispers, every console command with its full arguments, credentials typed into commands included). The raw file must stay complete, because the anticheat and investigations re-use it. Redaction happens only in **derived outputs of specific processes**, never in the master.

This document lives here and not in kog-2.0-server because the redaction function, the policy format and the reading rules belong to the library that parses and writes the format. What the archive holds and who may read the bucket is the archive note of the server repository (`docs/TEEHISTORIAN-ARCHIVE.md`, with #420); it should link here.

Status: `partial`. The function, the policy format, the manifest and the tests exist (section 7); the archive, the broker and the vendored detector do not.

## 1. Principles

1. **The raw file is the master.** It is never rewritten, normalised, re-encoded or "cleaned". Every tool that reads it opens it read-only.
2. **Redaction only writes new files.** A bug in redaction can produce a wrong copy; it cannot damage the master, because no code path writes to the master's location.
3. **Redaction is a function**, `redact(recording, policy) -> recording`, deterministic (same input and policy, same bytes) and versioned (the policy carries an id and a version; the output names them).
4. **The derived copy stays usable**: structure, timing, inputs, positions, joins and finishes are carried over byte for byte. Only the sensitive payloads are replaced by a typed placeholder.
5. **Policies are data**, reviewed like code, and explainable to staff: the manifest of every copy says which rule replaced how much.
6. **Which process gets which copy is decided by a table** (section 5), not by the caller's judgement.

## 2. The raw archive (the master)

What the master needs. "Known" is what the repositories show today; the server note says the same: nothing protects the archive in the repositories.

| Property | Design | State |
| --- | --- | --- |
| Immutable, write-once | The upload path creates an object once; no process has a delete or overwrite permission. Bucket object lock (WORM) where the store supports it (MinIO does; RustFS: not verified). | not built |
| Content-addressed | A SHA-256 over the plaintext of every file, stored **separately from the bucket** (a table next to `th_file`, plus a signed roll-up published daily so the table cannot be changed unseen). The historian already uploads with a SHA-256 checksum. | partly (upload checksum exists) |
| Restricted access | ZITADEL-gated service identities (the historian already uses STS `AssumeRoleWithWebIdentity`): the anticheat service may read; staff read through a web2 broker that writes an audit row; the redaction service may read and writes only into the derived bucket. Nobody else. | not built |
| Encryption at rest | Design for yes: envelope encryption at upload (a data key per file, wrapped by a key that is not on the archive host). The anticheat service unwraps in memory. The owner question is still open. | open |
| Read audit | Every read by a person goes through the broker (who, file id, reason). Reads by services are logged by identity and file, not by content. | not built |

**Conflict to settle: erasure.** web2 `docs/TEEHISTORIAN-IMPORT.md` section 11b plans `teehistorian.scrub`, which rewrites originals for an erased person. That is the one place where "immutable" has an exception required by law. Proposal: erasure is a separate, owner-approved identity that writes a **new version** of the object (the person's name, account id, session id and chat replaced by a stable pseudonym), records the retired SHA-256 in an audit table and is the only writer of the master bucket besides the upload. Normal processes still see an immutable store.

## 3. What a recording holds, and what the library reads (checked)

After #420 a recording adds no new item type:

- every chat line of both protocols as the existing `MESSAGE` item, packed as a 0.6 `Cl_Say`: the message id `17 << 1` (one byte, 34), the team flag, the NUL-terminated text;
- every console command as the existing console-command item, with the full arguments.

What `teehistorian-py` does with them (verified with synthetic files built by the library's writer, run on this repository's `main`; **not** run against a real file of a #420 server):

- `NetMessage(client_id, msg)` carries the raw message bytes, so a `Cl_Say` parses as a `NetMessage` whose `msg` starts with 34. Decoding the team and the text is a few lines of integer unpacking; `teehistorian_py.redaction.engine` has them. Readers that do not decode are not affected.
- `ConsoleCommand(client_id, flags, cmd, args)` carries the command and every argument.
- Every chunk, including `Unknown` (KoG chunks such as `kog-one-login@kog.tw`) and `AntiBot`, re-encodes to the same bytes (`chunk.write_to_buffer()`); the redaction run proves this per file and fails if a file does not.
- The header JSON is **not** preserved by the library's writer (key order: `tests/test_exact_match.py` is `xfail`). Redaction therefore copies the UUID and header bytes verbatim and never uses the writer's header.

Two things in #420 that matter here:

- A chat line starting with `/` is recorded in the chat **and** as a command. A login code typed as `/login <code>` is in both places. Redaction treats both.
- 0.7 whispers are handled in `PreProcessMsg` (`WhisperId`) and return before `OnSayNetMessage`, where #420 records the chat. As far as the code in the PR branch shows, a 0.7 whisper typed in the whisper mode is **not** recorded as chat at all; a `/w` typed as text is. Not verified by running a server. The redaction rules do not depend on it.

## 4. Derived copies

### 4.1 The function

`redact(data, policy)` in `teehistorian_py.redaction`:

1. Copy the UUID and header bytes verbatim.
2. Parse the stream. For every chunk, encode it unchanged; if the policy says the payload is sensitive, encode a replacement instead.
3. Prove that the unchanged encodings join to exactly the original stream (else stop: "the stream does not re-encode to itself"). Bytes after the end-of-stream chunk are copied verbatim.
4. Re-parse the output and compare chunk by chunk with the input: same number and types; every differing chunk must be a chat line or console command whose changed part is a placeholder; the team flag, client id, flags, command name and argument count are unchanged.
5. Return the bytes and a manifest.

Classes and placeholders:

| Class | Placeholder | What is replaced |
| --- | --- | --- |
| `chat` | `[redacted:chat]` | the text of a chat line (the team flag stays) |
| `whisper` | `[redacted:whisper]` | the text after `/w`, `/whisper`, `/c`, `/converse` in chat; the arguments of those commands |
| `command_args` | `[redacted:command_args]` | the text after `/<command>` in chat; the arguments of a console command, one placeholder per argument (the count stays) |

A command **name** is not redacted (`/login` stays visible, the code does not). Planned with the vendored detector (section 4.3), same mechanism: `device_code`, `password`, `token`, `personal`, replacing only the matching span of a chat line that the policy keeps.

A malformed `Cl_Say` (id 34 that does not decode) is replaced as a whole and counted under `malformed`: fail closed.

### 4.2 The manifest

Next to every derived file, `<name>.redaction.json`, deterministic (no timestamp; the store adds times):

```json
{
  "schema": 1,
  "tool": "teehistorian-py 2.0.0",
  "policy": {"id": "shared", "version": 1, "sha256": "..."},
  "input":  {"name": "<game uuid>.teehistorian", "sha256": "...", "bytes": 440000},
  "output": {"name": "<name>", "sha256": "...", "bytes": 439000},
  "chunks": {"total": 12000, "changed": 31},
  "redacted": {"chat": 20, "command_args": 7, "whisper": 4},
  "rules": {"chat": 20, "command:login": 5, "command:team": 2, "whisper-command": 4},
  "malformed": 0,
  "trailing_bytes": 0,
  "verified": true
}
```

The manifest never holds the replaced text. Rule names say what was replaced and how often, which is what a staff member needs to explain a copy.

### 4.3 Policies

Versioned data files in `policies/` (JSON; YAML too when PyYAML is installed), validated against a schema (unknown keys are rejected), hashed over their canonical form. Reviewed in pull requests like code. A policy change is a new `version`; a copy names the version that made it, so a copy can be re-made from the master when a policy changes. Nothing is edited in place.

Source of the classes: the sensitive-data rules of protocol #86 (`diagnostics/sensitive-rules.json`: login codes, tokens, email, phone, address, credential URLs, password phrases, card numbers, real names; a shared regex dialect without look-around so the same patterns run in Python). They are not forked: the file is **vendored with a commit pin** the way edgeservice vendors the protocol (a `vendor/protocol/COMMIT` file and a CI check that the vendored file equals the pinned commit). #86 is open: pin the commit after it merges. Mapping: `login_code` to `device_code`, `password_phrase` to `password`, `auth_token` to `token`, the rest to `personal`.

### 4.4 Failure modes

| Failure | What happens |
| --- | --- |
| A bug in the redaction code | A wrong copy. The master is untouched: the source is opened read-only, the destination must not exist (no overwrite, no same-file), the output is created exclusively and linked into place only when complete. |
| A chunk that does not re-encode identically | The run stops; no output. |
| A redaction that changed something it should not (or left a chunk changed without a placeholder) | The verification step stops the run; no output. |
| A malformed chat message | Replaced whole, counted. |
| Policy file invalid | Rejected before any file is read. |
| Rules miss a secret (a detector false negative) | Not detectable here. That is why the processes that leave the restricted zone use the strict policy (everything replaced), not the detector. |

## 5. Which process gets which view

| Process | View | Why |
| --- | --- | --- |
| Anticheat (service) | raw | needs inputs, positions and ticks exactly; sees chat only if a rule asks |
| Staff investigations | raw, through the broker, audited | a case may depend on the chat or a command |
| Appeals: evidence shown to staff | raw excerpt | same people as investigations |
| Evidence shown to the player | redacted (`shared`) | the player must not see other people's whispers or codes |
| Analytics and community metrics | redacted and aggregated | finishes, playtime and deaths need no text |
| Public, shared, exports | redacted (`shared`) after an admin decision to publish | nothing leaves the zone raw |
| ML and training sets | redacted (`shared`) | text of players is not training data |
| web2 importer (finishes) | raw, read-only identity inside the zone | it reads the stream and keeps facts, not text; it must not store chat |

The table is data for the access layer (which identity may read which bucket), not a convention.

## 6. Anticheat reuse

What the anticheat needs from the raw file: the **items and ticks**, not the text. Inputs (`InputNew`, `InputDiff`), positions (`PlayerNew`, `PlayerDiff`, `PlayerOld`), the tick markers (`TickSkip`), `Join`, `JoinVer6`, `Drop`, `PlayerTeam`, finishes (`PlayerFinish`; team finishes arrive as `Unknown` today), `DdnetVersion`, `AntiBot`, and the KoG chunks as `Unknown` bytes.

Reading it without touching it:

```python
import teehistorian_py as th

for chunk in th.Teehistorian.from_file(path):   # read-only, bounded, incremental
    ...
# or: th.Teehistorian(open(path, "rb").read())
```

- Never pass a raw file to `TeehistorianWriter` and never `save` over a master. The writer does not preserve the header byte for byte.
- Use the parser limits (`max_input_bytes`, `max_chunks`, ...) for files from outside the zone.
- A derived copy parses with the same code. Analysis that only needs inputs, positions and ticks gives the same result on a copy, because those bytes are identical; this is checked by the tests (every unchanged chunk is compared).

**Compatibility promise for the raw format** (what must not change): the UUID and JSON header; the item framing and the variable-width integers; the existing item layouts and the UUIDs of the extension items (`kog-one-login@kog.tw`, `session-id@kog.tw`, ...). New information is added only as **new** extension items or inside existing items the way #420 does (chat in `MESSAGE`, arguments in the command item); an item is never reinterpreted. A reader that skips what it does not know must keep working.

## 7. Built, planned, open

In open pull requests of this repository:

1. `teehistorian_py.redaction`: `redact()`, `redact_file()`, `verify()`, the policy loader and schema, the manifest, `policies/shared.json`, tests (golden fixtures from the library's writer, seeded random round trips, hypothesis properties where installed).
2. The command `teehistorian-py redact <in> <out> --policy <file>` (separate pull request).

Planned: the vendored detector and the `device_code` / `password` / `token` / `personal` classes for policies that keep chat; a Rust fuzz target for the reader (the repository has no fuzz setup; the random round-trip tests are the stand-in); the broker, bucket policy and encryption in the infrastructure repositories.

Open owner questions: encryption at rest (design assumes yes); who holds the wrapping key; the erasure exception (section 2); whether the "evidence shown to the player" view needs a stricter policy than `shared`; where derived copies live and for how long (the retention text of web2 `docs/legal/RETENTION.md` names the raw archive only).
