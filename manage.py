"""Edit one XCL2 offline pack and keep the repository manifest in sync."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
manifest_file = root / "manifest.json"
manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("command", choices=["unpack", "pack"])
parser.add_argument("code", choices=manifest["languages"])
parser.add_argument("input_or_output", type=Path)
args = parser.parse_args()
pack_file = root / "packs" / (args.code + ".json.gz")
if args.command == "unpack":
    content = json.loads(gzip.decompress(pack_file.read_bytes()))
    args.input_or_output.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
else:
    content = json.loads(args.input_or_output.read_text(encoding="utf-8-sig"))
    strings = content["strings"]
    if content["schema"] != 1 or content["code"] != args.code or not isinstance(strings, dict) or not strings:
        parser.error("Unexpected language code, schema, or entry list.")
    if any(not k.startswith("Str_") or not isinstance(v, str) or not v.strip() or len(v) > 65536 for k, v in strings.items()):
        parser.error("Each Str_ key needs a nonempty text value of up to 65536 characters.")
    raw = json.dumps(content, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    packed = gzip.compress(raw, compresslevel=9, mtime=0)
    if len(packed) > 2 * 1024 * 1024 or len(raw) > 8 * 1024 * 1024:
        parser.error("Pack exceeds the launcher size limit.")
    pack_file.write_bytes(packed)
    manifest["languages"][args.code] = {"sha256": hashlib.sha256(packed).hexdigest(), "bytes": len(packed)}
    manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
