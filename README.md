# Frappe Read-Only MCP — v0.2.0 pilot

A ChatGPT plugin connecting directly to native Frappe MCP over HTTPS using individual OAuth. No Bench app, custom server script, Frappe core patch, Flow model provider or middleware is needed for the proposed direct connection. Target: Frappe v16.62.2. Discovery infrastructure verified on the target site; authenticated interoperability and action enforcement are NOT yet verified.

## Security release gate

**Do not connect a privileged production user or publish to the workspace until the host enforces the eight-tool allowlist.** The `mcp` OAuth scope limits endpoint access, not read/write operations. Skill instructions and MCP annotations are not security controls. If host action controls are unavailable, stop the direct production rollout; use a restricted test account only for controlled discovery or revisit a server-side gateway. Restrict test data to non-sensitive fixtures. Method discovery may expose metadata beyond record permissions; review separately. Native search/fetch for Company Knowledge is not implemented.

## Frappe setup (site administrator)

1. Use a canonical HTTPS hostname with a valid certificate. Set the site URL consistently. The source manifest uses a nonoperational example hostname. Supply the actual canonical hostname at build time or use the experimental template mode if eligible. Keep deployment-specific archives private.
2. System Settings > AI Agents: enable MCP; optionally set Server Name and Agent Instructions. Instructions are guidance, not enforcement.
3. OAuth Settings: enable Show Auth Server Metadata (`show_auth_server_metadata`), Show Protected Resource Metadata (`show_protected_resource_metadata`) and Enable Dynamic Client Registration (`enable_dynamic_client_registration`). Keep authorization consent enabled. Review existing site-wide OAuth policy before enabling DCR; monitor and revoke unused registrations. No credentials belong in this repository.
4. Role: create an unassigned role named `MCP Access`, with no Desk access or DocType permissions. Add it to System Settings > AI Agents > Additional Allowed MCP Roles (`additional_mcp_roles`). This makes the MCP-specific challenge advertise scope `mcp` in the examined v16.62.2 source. Existing System Users remain eligible; assigning the role to other users expands eligibility. This role is not a read-only permission or an exclusive access gate.
5. Flow: no additional setup for native MCP. If Flow is already configured, inspect permitted Flow Agent and Flow Tool metadata through native document tools. Full imported tool argument schemas and Flow knowledge access are not verified. Do not run agents or configure a model provider for this plugin.

## Nginx / Virtualmin troubleshooting

If discovery returns the website homepage, inspect the effective vhost (`sudo nginx -T`). A Virtualmin rule `location ^~ /.well-known/ { try_files $uri /; }` intercepted discovery on the pilot site. Back up the actual vhost outside included config directories. The following replacement worked on the target using its existing `@webserver` proxy; adapt to your configuration, preserve existing ACME/static handling and review security.txt and other well-known routes:

```nginx
location ^~ /.well-known/acme-challenge/ {
    try_files $uri =404;
}
location ^~ /.well-known/ {
    try_files $uri @webserver;
}
```

Run `sudo nginx -t` then `sudo systemctl reload nginx` only if validation passes. Persist changes in Virtualmin's managed configuration. Roll back from backup and test/reload if needed. No Bench restart required for this routing change.

## Verify public discovery

```sh
SITE=https://frappe.example.com # replace for your deployment
for path in /.well-known/oauth-authorization-server /.well-known/oauth-protected-resource /.well-known/oauth-protected-resource/api/v2/mcp; do
  curl -fsS "$SITE$path" | python3 -m json.tool
done
curl -i -X POST "$SITE/api/v2/mcp" -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

Expect JSON metadata, correct HTTPS issuer, S256 PKCE, registration and token endpoints, MCP resource scope `mcp`, and HTTP 401 with `WWW-Authenticate` referencing the MCP-specific protected resource and scope. If the public route fails, compare a local Gunicorn GET with correct Host, X-Frappe-Site-Name and X-Forwarded-Proto headers. Do not disable TLS verification.

## Install in ChatGPT

Manual Upload Plugin Archive produced a personal, desktop-only installation in the pilot. Do not use it for workspace deployment. Use the Plugin Creator cloud/workspace creation flow with the existing remote MCP server. Confirm WORKSPACE ownership and browser availability independently before sharing. Authenticate through Frappe using a restricted test account, never enter credentials into chat. Dynamic client registration is requested with scope `mcp`; actual consent and token exchange remain to be tested. Verify OAuth Client and token configuration in Frappe without copying secrets. Do not share the plugin before validating host action controls.

## Required action policy

Enable only `search_doctypes`, `get_doctype_schema`, `search_methods`, `get_method_schema`, `list_document_methods`, `list_documents`, `get_document`, `count_documents`. Disable `create_document`, `update_document`, `delete_document`, `call_method`, `call_document_method` and all unknown or new actions. The portable manifest does not document an enforceable allowlist. If the host cannot enforce this, do not approve privileged use.

## Acceptance tests (pending except public discovery)

- Authenticate two distinct restricted users; verify identity and isolation, token scope and revocation.
- Discover standard/custom DocTypes and schemas; inspect method metadata without execution.
- Retrieve synthetic records, count and paginate; verify field and record restrictions, custom permission hooks and child tables.
- Discover authorized safe Flow metadata, without executing agents or tools.
- Inspect enabled actions and ensure unknown/write actions cannot be invoked; perform negative tests only in a disposable test environment, never mutate production to test security.
- Confirm newly introduced actions are disabled and permissions withdrawal takes effect.
- Confirm credential and secret fields are not exposed. If not enforceable, stop production rollout.

## Build

From the repository root, choose one build mode:

```sh
python3 build.py --hostname frappe.your-company.com
python3 build.py --template
```

The first produces a fixed-host private deployment package. The second adds the documented OpenAI `urlTemplates` extension (`https://{hostname}/api/v2/mcp`) and retains a nonoperational example URL in the source. Template activation and hostname substitution require platform eligibility and have not been tested; do not assume they work in Business workspaces. Neither mode establishes browser compatibility or workspace ownership merely by building an archive. Configure the hostname through the supported host UI if eligible; otherwise use the fixed-host build. Each user must complete OAuth independently (DCR, `mcp` scope); do not collect passwords, access tokens or client secrets in plugin settings. Changing hosts requires a fresh authorization against the new issuer. Validate the hostname and issuer before consent. The archive is written alongside the repository; never commit deployment-specific archives or credentials. The script validates package structure and manifest basics, not remote behavior.

The public repository's earlier history may still contain the pilot hostname; removal from the current tree does not erase history.

## Removal

Disconnect the plugin and revoke its OAuth grants/client where appropriate. Remove the dedicated additional role only if no other integration relies on it. Restore previous OAuth settings only after checking other clients; preserve working discovery routing if used elsewhere. Do not remove unrelated Flow or Frappe settings.

## References

- https://github.com/frappe/frappe/tree/version-16/frappe/mcp
- https://github.com/frappe/frappe/blob/version-16/frappe/mcp/access.py
- https://github.com/frappe/frappe/blob/version-16/frappe/integrations/oauth2.py
- https://github.com/frappe/frappe/tree/version-16/frappe/flow
- https://agent-plugins.org/schemas/1.0.0/plugin.schema.json
- https://agent-plugins.org/schemas/1.0.0/mcp.schema.json

Repository target: buff0k/frappe-mcp-readonly (public source, private deployment). No plugin directory release or licence grant has been made.
