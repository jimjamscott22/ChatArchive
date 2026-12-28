# ChatArchive High-Severity Remediation Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` or `superpowers:subagent-driven-development` to implement the approved plan task by task. The checkboxes track implementation and verification.

**Goal** Close the Windows distribution credential exposure and the cleartext LAN bearer-token exposure identified at `ce1ec8e`.

**Architecture** Keep Windows runtime state in the current user's local application data directory, and package releases from a fresh staging directory. Bind the application to loopback and serve the built UI and API at one HTTPS origin through a reverse proxy on the same host.

**Tech stack** PowerShell, PyInstaller, Python, FastAPI, Uvicorn, React, and Vite.

**Scope** Two independently deliverable fixes. The scan findings are captured below with source links. Database permissions and the other scan findings are outside this plan. The plan assumes the LAN proxy can run on the ChatArchive host and clients can trust the certificate for the chosen hostname.

## Review focus

- A previously configured Windows build contains a legacy `.env` and log. The new shareable archive contains neither file, and the build preserves the old directory.
- The EXE starts from a different working directory. It resolves the same per-user settings and writes logs to the same per-user directory.
- A deployed user still has `CHATARCHIVE_HOST=0.0.0.0`. Startup fails with a message that tells them how to switch to HTTPS.
- The frontend is served through HTTPS on a standard or custom port. Token verification and authenticated API calls use the same browser origin.
- A LAN client tries the backend port directly. The application is reachable through HTTPS only, and the proxy still enforces the backend bearer check.

## 1. Separate Windows release files from local credentials

At the scanned revision, the build output told operators to share the entire directory and to put a live `.env` beside the executable. An already-configured distribution can carry the archive token and Supabase credentials. [Scanned build instructions](https://github.com/jimjamscott22/chatarchive/blob/ce1ec8eafd821b57dcb0122776a9916b09c32d5f/build.ps1#L67-L71)

**Files** Add `backend/app/runtime_config.py` and `backend/tests/test_runtime_config.py`. Update `backend/app/auth.py`, `backend/app/database.py`, `backend/app/supabase_client.py`, `backend/app/main.py`, `backend/tests/test_auth.py`, `build.ps1`, `README.md`, and `docs/DEVELOPMENT.md`. Use `backend/windows_launcher.py` as the dedicated frozen entry point in `chatarchive.spec`.

- [x] Define `resolve_runtime_paths(*, frozen: bool, local_app_data: str | None) -> RuntimePaths` in `app.runtime_config`, with `env_file: Path` and `log_file: Path | None`. In a frozen Windows build, resolve `%LOCALAPPDATA%\ChatArchive\.env` and `%LOCALAPPDATA%\ChatArchive\chatarchive.log`. In source runs, resolve the repository's `backend/.env` and keep console logging. Fail with an actionable startup message if the frozen user data directory cannot be resolved.
- [x] Add `load_runtime_env() -> None` and use it in the app's three configuration consumers. Pass the resolved path explicitly to the dotenv loader and give process environment variables precedence. Set up frozen logging before configuration-dependent imports so a startup failure tells the operator where to place credentials. Update the auth test fixture to stub the shared loader and keep the config tests independent of the database bootstrap.
- [x] Build into a new directory created for each PyInstaller run. Check the PyInstaller exit code and the staged executable before packaging. Publish the shareable ZIP from that staging directory only. Reject `.env`, `.env.*`, and runtime logs in the staged tree before creating an archive. Print the ZIP as the shareable artifact and the per-user config path as the setup location. Leave existing builds and any legacy `.env` files in place.
- [x] Document that existing Windows operators should move their own `.env` to the new location before starting the upgraded EXE. A legacy file beside the executable should produce a clear setup failure if the required environment variables are missing. If a configured copy was already shared, rotate the affected ChatArchive and Supabase credentials through the relevant account controls and update the local configuration.
- [x] Run `uv run pytest tests/test_runtime_config.py tests/test_auth.py -q` from `backend/`. Cover source and frozen paths, explicit environment precedence, absent or unusable `%LOCALAPPDATA%`, and a decoy `.env` beside the executable or in the working directory.
- [ ] On Windows, run `.\build.ps1` with an older output directory containing a synthetic `.env` and log. Inspect the resulting ZIP, then start the extracted EXE from another working directory using a disposable test configuration under `%LOCALAPPDATA%`.

**Done when** The ZIP contains the program and its dependencies, the EXE reads only the documented per-user file in frozen mode, and its log stays in the user data directory. The native Windows packaging and startup checks are required to verify the distribution fix.

## 2. Serve LAN traffic through HTTPS and enforce loopback binding

At the scanned revision, the built-in Uvicorn launch paths honored a LAN bind without TLS, and the browser sends an archive-wide bearer token. The frontend also inferred the API origin from port `8000`, so an HTTPS proxy on the standard port would send the browser to the wrong backend. [Scanned Uvicorn startup](https://github.com/jimjamscott22/chatarchive/blob/ce1ec8eafd821b57dcb0122776a9916b09c32d5f/backend/app/main.py#L2332-L2361) · [Scanned API origin and bearer handling](https://github.com/jimjamscott22/chatarchive/blob/ce1ec8eafd821b57dcb0122776a9916b09c32d5f/frontend/src/api.ts#L1-L36)

**Files** Add `backend/tests/test_runtime_bind.py` and `frontend/src/api.test.ts`. Update `backend/app/runtime_config.py`, `backend/app/main.py`, `frontend/src/api.ts`, `README.md`, `docs/DEVELOPMENT.md`, and `AGENTS.md` where it describes the bind and API URL.

- [x] Add `resolve_bind_host(raw_host: str | None) -> str` to `app.runtime_config`. Default to `127.0.0.1`, normalize `localhost` to `127.0.0.1`, accept numeric loopback addresses, and reject wildcards, LAN addresses, and other hostnames. Route the normal and frozen startup paths through that check before calling Uvicorn. Use the selected loopback address in the bundled browser launch URL, with brackets for IPv6. Tell operators with `CHATARCHIVE_HOST=0.0.0.0` to remove that setting and use the proxy endpoint. The documented proxy uses the default IPv4 loopback address.
- [x] Resolve the built UI's API base from the browser origin, including its scheme and port. Keep `http://localhost:8000` for the local Vite development server. Limit that development branch to a loopback HTTP page on the configured Vite port and verify the default Vite build uses its own origin. Use the same base for token verification, ordinary API requests, imports, and resource downloads. [Vite built-in environment flags](https://github.com/vitejs/vite/blob/v7.3.5/docs/guide/env-and-mode.md#built-in-constants)
- [x] Document a same-host HTTPS reverse proxy that serves the full app at the root of a dedicated hostname and forwards to `127.0.0.1:8000`. Require a certificate trusted by LAN clients. Expose only the HTTPS app endpoint on the LAN, keep port `8000` private, and leave a plain HTTP app listener disabled. Existing loopback usage continues over local HTTP.
- [x] From `backend/`, run `uv run pytest tests/test_runtime_bind.py tests/test_auth.py -q` and `uv run pytest tests/ -q`. Cover the default, `localhost`, IPv4 and IPv6 loopback, and rejected non-loopback binds. From `frontend/`, run `npm test` and `npm run build`. Cover Vite development, bundled local HTTP, HTTPS on port `443`, and HTTPS on a nonstandard port.
- [x] Verify the built UI through a disposable same-host HTTPS proxy over loopback.
- [ ] In the target deployment, use a second LAN client to load the built UI over HTTPS. Use a throwaway application token to verify login and an authenticated read, then check in browser network tools that both requests stay on the HTTPS origin. Verify an API request without the token returns `401`, direct LAN access to port `8000` is unavailable, and local launch still works. If the previous plain HTTP LAN setup was used, rotate the app token after switching over and re-enter it at the HTTPS origin.

**Done when** An ordinary launch cannot expose the cleartext application listener to the LAN, and a remote browser can sign in and read the archive entirely through the HTTPS origin. Frontend tests and a build verify application logic. The second-client check verifies deployment behavior.

## Verification record

- The PowerShell packaging simulation retained an older configured directory, produced a clean archive, and refused to publish artifacts after build failures or on detecting staged environment files, logs, or links.
- A Linux PyInstaller build ran the frozen launcher from another working directory, loaded its temporary user configuration, and rejected a non-loopback bind. Native Windows packaging and launch remain open.
- The built frontend signed in and displayed a fixture conversation through Caddy over HTTPS on port `18443`. A separate curl check validated the test CA and received `401` without a token. The backend and proxy were bound to loopback during this check. Deployment certificate trust and network isolation still need verification from a second LAN device.
