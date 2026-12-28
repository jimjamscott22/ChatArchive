# Development Setup

## Backend
1. Install dependencies with `uv`:
   ```bash
   cd backend
   uv sync
   ```
2. Initialize the database:
   ```bash
   uv run python init_db.py
   ```
3. Run the API:
   ```bash
   uv run python -m app.main
   ```

## Frontend
1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```
2. Start the dev server:
   ```bash
   npm run dev
   ```

The local Vite server calls the API at `http://localhost:8000`. A built frontend uses the origin that served the page, with the same scheme, hostname, and port for API requests.

## HTTPS access on your LAN

1. Build the frontend with `npm run build` from `frontend/`, then start the backend. The bundled Windows build already includes the frontend. Keep `CHATARCHIVE_HOST` unset or set it to `127.0.0.1` for the proxy example below. The built-in launchers accept only loopback binds. Remove any old `CHATARCHIVE_HOST=0.0.0.0` setting before restarting.
2. Give the app a LAN hostname that resolves to the proxy host. On that same host, configure an HTTPS reverse proxy for the entire site at the root of the hostname. For a dedicated Caddy instance with an internal CA, use the following `Caddyfile` and replace `chatarchive.home.arpa` with your LAN hostname.

   ```caddyfile
   {
       auto_https disable_redirects
   }

   chatarchive.home.arpa {
       tls internal
       reverse_proxy 127.0.0.1:8000
   }
   ```

   With an existing shared proxy, apply equivalent settings for this site and account for any other sites before changing global options. Trust the issuing CA on each client when using an internal certificate. Allow the LAN to reach the app's HTTPS port only. Keep port `8000` private and leave the app's HTTP listener unavailable from the LAN. [Caddy HTTPS settings](https://caddyserver.com/docs/caddyfile/options#auto-https) · [Internal certificates](https://caddyserver.com/docs/caddyfile/directives/tls)
3. From a second LAN device, open the HTTPS URL, enter the application token, and open an archived conversation. In browser network tools, confirm that the token check and API requests use the same HTTPS origin. Confirm that direct access to the ChatArchive host on port `8000` fails. If you previously used ChatArchive over plain HTTP on the LAN, rotate `APP_API_TOKEN` after switching, restart the app, and enter the new token at the HTTPS origin.

## Windows distribution

From the repository root on Windows, run `.\build.ps1` after syncing the backend environment. The script prints the path to the shareable `ChatArchive.zip`. Its input is a fresh PyInstaller output directory, with environment files, logs, and links rejected before packaging.

The packaged application reads `%LOCALAPPDATA%\ChatArchive\.env` and writes `%LOCALAPPDATA%\ChatArchive\chatarchive.log`. Process environment variables take precedence. Source runs read `backend/.env` and log to the console. For an upgrade, move your existing `.env` from the executable's directory into `%LOCALAPPDATA%\ChatArchive` before launch.

## Export bundle resources

Apply the additive PostgreSQL migration before deploying bundle import:

```bash
cd backend
uv run python migrate_add_bundle_resources.py
```

The migration is idempotent. It adds provider project provenance, import
manifest counters, the `resources` table, and resource search indexes.

Bundled binary resources use the configured `SUPABASE_BUCKET_NAME`. The bucket
must be private; resource content is downloaded by the backend and served
through bearer-token-protected API endpoints. Do not use public object URLs for
imported resources.

## One-command local run

From the repo root:

```bash
./run-chatarchive.sh
```

This script:
- runs `uv sync` in `backend/`
- runs `npm install` in `frontend/` if needed
- starts both dev servers together
