"""Build a deployment-specific or experimental template plugin archive."""
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import json
import re
import zipfile

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
mode = parser.add_mutually_exclusive_group(required=True)
mode.add_argument("--hostname", help="Canonical DNS hostname, without scheme or path")
mode.add_argument("--template", action="store_true", help="Experimental host-configurable package; requires platform eligibility")
args = parser.parse_args()

manifest = json.loads((root / "plugin.json").read_text())
mcp = json.loads((root / "mcp.json").read_text())
server = mcp["mcpServers"]["frappe"]
if args.hostname:
    host = args.hostname.lower()
    if len(host) > 253 or "." not in host or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in host.split(".")) or host.endswith(".example.com") or host == "example.com":
        parser.error("Supply a real canonical DNS hostname without scheme, port or path")
    server["url"] = f"https://{host}/api/v2/mcp"
    server["extensions"]["com.openai"].pop("urlTemplates", None)
else:
    server["extensions"]["com.openai"]["urlTemplates"] = ["https://{hostname}/api/v2/mcp"]

assert manifest["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
assert re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])
assert len(manifest["extensions"]["com.openai"]["interface"]["shortDescription"]) <= 30
assert mcp["$schema"] == "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
assert server["type"] == "streamable-http" and urlsplit(server["url"]).scheme == "https"
auth = server["extensions"]["com.openai"]["auth"]
assert auth["type"] == "oauth" and auth["client"] == {"mode": "dcr"}
assert auth["defaultScopes"] == auth["baseScopes"] == ["mcp"]
files = ["plugin.json", "README.md", "assets/icon.png", "skills/frappe-readonly/SKILL.md"]
assert all((root / f).is_file() for f in files)
assert (root / files[-1]).read_text().startswith("---\nname: frappe-readonly\ndescription: ")
suffix = "template" if args.template else "deployment"
out = root.parent / f"{manifest['name']}-{manifest['version']}-{suffix}.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(root / f, f)
    z.writestr("mcp.json", json.dumps(mcp, indent=2) + "\n")
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None and set(z.namelist()) == set(files + ["mcp.json"])
    assert json.loads(z.read("mcp.json")) == mcp
print(out)
