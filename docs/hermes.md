# Hermes spoke

The `hermes` module turns a machine into a spoke of the Hermes hub, which runs on the homelab k8s and hosts all 12 bots.

## Why spokes have no bots

- The hub is the single source of truth for every bot, along with its memory, routines, and connectors.
- A spoke runs only the default agent, which acts as the machine's hands: terminal, local repos, and Claude Code.
- Nothing is imported on a spoke, so routines are never duplicated. The Grok importer is never run.

## Install

```sh
HERMES_HUB_KEY=... ./install.sh hermes
```

- Installs Hermes with the official script (`--non-interactive`). uv and npm use the public registries.
- Writes these settings to `~/.hermes/.env` (chmod 600): `API_SERVER_ENABLED=true`, `API_SERVER_HOST=0.0.0.0`, `API_SERVER_PORT=8642`, and an `API_SERVER_KEY` that is generated once.
- Profiles that include `kde` also install Hermes Desktop (`hermes desktop --build-only`).
- Merges Desktop keybinds and seeds missing UI defaults into `~/.hermes/ui-preferences.json`. Keybinds (`hermes.desktop.keybinds`): Alt+A dictate, previous/next tab on Ctrl+Shift+Tab / Ctrl+Tab and Ctrl+PageUp / Ctrl+PageDown plus Alt+H / Alt+L, Alt+1-9 tab slots, Alt+Q close tab, Ctrl+D (default profile) unbound, `layout.editMode` unbound. Other keybind overrides stay. `view.reopenTab` and `session.newTab` are not set. Seed-if-missing `values` include always-external links, sidebar grouping, the Nous cyan theme, and the custom lime and cyan accent themes. A key already present in `values` is left as the user set it. A matching file is left unchanged, including `revision`.
- When the resolved profile sets `DESKTOP_HUB_URL`, writes `~/.hermes/gateway-connections.json` so Desktop's primary connection is the hub (`https://hermes.pufferfish-cod.ts.net` on the personal profile). First launch asks for a one-time hub sign-in instead of the local provider setup screen. Other connections, tokens, headers, and extra fields stay. A matching file is left unchanged, including `revision`.
- Plasma skips `~/.local/share/icons/hicolor` without `index.theme`, so `Icon=hermes` draws nothing. The install writes that index, points `Icon=` at the installed PNG, sets `StartupWMClass=Hermes` (a packaged window still matches `com.nousresearch.hermes.desktop`), and sets `desktop.manage_launcher_entry` false so Hermes does not rewrite the entry.
- Sets the timezone to `America/New_York` and writes a one-line `SOUL.md` role.
- Runs the gateway with the systemd user unit `hermes-spoke.service`. Coder has no systemd, so `start_hermes = true` starts it at install instead (`ensure_hermes_gateway`, the same approach as `start_tailscale`).
- Hermes still needs a model provider. Configure it once with `hermes setup` or `hermes config set`.

## Peering (both ways)

- On the spoke: `HERMES_HUB_KEY=... hermes-spoke peer-hub` adds the peer `hub`.
- On the hub: run the line printed by `hermes-spoke hub-cmd`.
- After that, `message_agent(target="hub")` works from the spoke, and `target="<hostname>"` works from the hub.

## Hub URL per profile

`hermes/hub.<profile>.env` is resolved with `resolve_asset`:

- `home` (the default `hub.env`): `HUB_URL=http://hermes-api.pufferfish-cod.ts.net:8642` on the personal tailnet (spoke API). `DESKTOP_HUB_URL=https://hermes.pufferfish-cod.ts.net` is the Desktop/Webapp URL. This host is being added in a separate homelab PR.
- `work` and `coder`: `HUB_URL=http://kai-hermes-hub:8642` on the work tailnet. `DESKTOP_HUB_URL` is unset, so install does not add a personal-tailnet Desktop connection.

## kai-g727

The old trial `~/.hermes` is moved to `~/.hermes.trial-bak`. This happens once: it is skipped if `~/.hermes/.spoke` or the backup already exists.

## Secrets

- Keys are never committed.
- The spoke key exists only in `~/.hermes/.env` and is printed only by `hermes-spoke key` or `hermes-spoke hub-cmd`.
- The hub key comes from `HERMES_HUB_KEY` at install time.
