# Product setup instructions

## Trae IDE 3.6.4

Measured on this machine. Bundle `/usr/share/trae`, user data `/home/marcus/.config/Trae`.

### Manual setup

1. Settings → Models → Add model → provider **Custom (OpenAI Compatible)**. Provider id `custom_openai_compatible`. Auth type `API_KEY` is `0`.
2. API format: **OpenAI Chat Completions**.
3. Base URL: `https://nex-global.risegen.ai/v1` with the **Full URL** switch **OFF**. Trae appends `/chat/completions`. Do not put `/chat/completions` in the base when that switch is off.
4. API key: from `risegen-access-keys` Family A.
5. One gateway model id per custom model. Trae does not import `GET /v1/models` by itself. Display name: `RiseGen · {id}`.
6. `config_source`: `Personal` is `3`. Preset Trae models use `config_source` `1`.

### Local cache

SQLite database: `/home/marcus/.config/Trae/User/globalStorage/state.vscdb`, table `ItemTable`.

Keys: `{userId}:AI.agent.model.model_list_map` and `{userId}_AI.agent.model.model_list_map`. `userId` on this install is the non-default key of `host_map` in `/home/marcus/.config/Trae/ModularData/ckg_server/local_env.json`. Measured `userId`: `7700055224313349127`. Host: `https://coresg-normal.trae.ai`.

Each value is a JSON object whose keys are function names (`builder`, `chat_v3`, `solo_agent`, and others) and whose values are lists of model objects.

### Durable registration

Trae's own `add_custom_model` call to that host, using the in-process Trae session. `ModelService.setOriginModelListMapAndCache` replaces the map with the server list (poll about 600s, and when the model-settings screen is open). A local sqlite insert is best-effort for the open window, not the durable record.

No Trae session token is on disk. Do not call that host from the script.

### Registering a provider's models (procedure to use)

Use Trae's own **Settings → Models → Add Model** dialog, driven over the remote-debugging port. It calls the real `add_custom_model`, so the entry is durable. Verified live on 2026-11-15 (Trae 1.107.1, Electron 39) for the nine Tencent models.

```bash
# Trae started with --remote-debugging-port=9333 and signed in
node scripts/trae_add_models.mjs --provider tencent --dry-run   # plan: add / rename / skip
node scripts/trae_add_models.mjs --provider tencent             # apply, then read back
```

The script reads `GET /v1/models`, keeps rows whose `provider` matches, adds the missing ones, renames the ones that exist without the provider label, and compares Trae's list with the gateway list at the end (exit 1 on any difference). The API key comes from `~/.risegen/credentials.json` and is never printed.

Facts that cost time to discover:

- The remote-debug target is the `solo-lite.html` page (title `Agent`). Do not hunt for the model service object: the renderer exposes only an IPC proxy that answers any method name, and `addCustomModel` found that way fails with `Method not found`.
- The model picker footer **Add Model** navigates to Settings → Models. That page has its own **Add Model** button, then **Custom Model** opens the form.
- Use real mouse events (`Input.dispatchMouseEvent`) and `Input.insertText`. A synthetic `element.click()` does not open the picker portal.
- The form has no description field. Put the provider in **Display Name** (max 64 chars): `RiseGen · Tencent · {id}`.
- The default **Test and Add** sends one chat request with an `image_url` part. The gateway answers 422 `unsupported_content_part` for text-only models, which is the probe failing, not the model. Use **Save Directly**.
- Editing a model: pencil icon in the Actions column; an empty API key field keeps the current key; the save button is **Save Model**.
- A provider's ids can collide with other providers' labels (for example `kimi/kimi-k3` next to `kimi-k3`). Match the exact row text.
- Re-run `GET /v1/models` first: the gateway list is the source of truth and changes.

### Seed script (fallback only)

`scripts/seed_trae_cache.py` populates the local SQLite cache with all gateway models. Best-effort: Trae's server sync may overwrite it. Prefer the procedure above.

## Generic OpenAI SDK or curl

```python
from openai import OpenAI

client = OpenAI(
    base_url="https://nex-global.risegen.ai/v1",
    api_key="{user_api_key from Family A}",
)
# model id from GET /v1/models
```

```bash
curl https://nex-global.risegen.ai/v1/chat/completions \
  -H "Authorization: Bearer {user_api_key}" \
  -H "Content-Type: application/json" \
  -d '{"model":"{id}","messages":[{"role":"user","content":"hello"}]}'
```

## Cursor

Settings → Models → override the OpenAI base URL to `https://nex-global.risegen.ai/v1`. API key from Family A. Add model ids from `GET /v1/models`. This matches Cursor's OpenAI-compatible override. The exact menu label can move.

## Codex CLI

In `~/.codex/config.toml`:

```toml
openai_base_url = "https://nex-global.risegen.ai/v1"
```

Do not invent other toml keys.

## Claude Code

Claude Code speaks the Anthropic Messages shape. Do not set `ANTHROPIC_BASE_URL` to the RiseGen OpenAI base. No Anthropic adapter was found for this gateway. The gateway path for Claude Code is not established. Do not invent a base URL.