from pathlib import Path
import json, zipfile, re
root = Path(__file__).resolve().parent
manifest = json.loads((root / 'plugin.json').read_text())
mcp = json.loads((root / 'mcp.json').read_text())
assert manifest['$schema'] == 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json'
assert re.fullmatch(r'\d+\.\d+\.\d+', manifest['version'])
assert len(manifest['extensions']['com.openai']['interface']['shortDescription']) <= 30
assert mcp['$schema'] == 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json'
server = mcp['mcpServers']['frappe']
assert server['type'] == 'streamable-http' and server['url'].startswith('https://')
auth = server['extensions']['com.openai']['auth']
assert auth['client'] == {'mode':'dcr'} and auth['defaultScopes'] == ['mcp'] and auth['baseScopes'] == ['mcp']
files = ['plugin.json','mcp.json','README.md','build.py','assets/icon.png','skills/frappe-readonly/SKILL.md']
assert all((root / f).is_file() for f in files)
assert (root / files[-1]).read_text().startswith('---\nname: frappe-readonly\ndescription: ')
out = root.parent / f"{manifest['name']}-{manifest['version']}.zip"
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files: z.write(root/f, f)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None and set(z.namelist()) == set(files)
print(out)
