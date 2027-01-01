# PS5 Payloads Mirror

Automated custom repository and binary mirror for [PS5 Payload Manager (`pldmgr`)](https://github.com/itsPLK/ps5-payload-manager).

Every **hour** (at minute `:23` UTC to avoid top-of-hour scheduler congestion), GitHub Actions polls every upstream repository, JSON update manifest (`manifest_url`), or direct URL configured in [`sources.json`](./sources.json), downloads/extracts updated `.elf` and `.bin` payloads (including from `.zip` / `.tar.gz` archives), computes SHA-256 checksums, mirrors the binaries to a rolling GitHub Release (`payloads-mirror`), and publishes `payloads.json` to **GitHub Pages**.

---

## Mirrored Payloads

> Full per-payload details (IDs, authors, filenames, SHA-256 checksums, and upstream asset URLs) are automatically maintained in [`PAYLOADS.md`](./PAYLOADS.md).

<!-- PAYLOADS_START -->
| Payload | Version | Description | Last Updated | Source | Direct Download |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ps5upload** | `v14.0.23` | Fast, reliable transfers from your computer or phone to your PS5 (requires companion app) | `2027-01-01` | [Source](https://github.com/phantomptr/ps5upload/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5upload_v14.0.23.elf) |
| **kstuff-ng (14.xx)** | `v0.2.0` | Next-generation kstuff payload for jailbroken PS5 consoles (FW 14.xx) | `2026-12-31` | [Source](https://github.com/Fenix46/kstuff-ng-14.xx/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/kstuff-ng-14xx_v0.2.0.elf) |
| **zftpd (PS4)** | `v1.9.0` | Zero-copy FTP daemon for jailbroken PS4 consoles (port 2120) | `2026-12-30` | [Source](https://github.com/seregonwar/zftpd/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/zftpd-ps4_v1.9.0.elf) |
| **zftpd** | `v1.9.0` | Zero-copy FTP daemon for jailbroken PS5 consoles (port 2120) | `2026-12-30` | [Source](https://github.com/seregonwar/zftpd/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/zftpd_v1.9.0.elf) |
| **PS5 Web File Manager** | `v1.19` | PS5 file manager with HTTP web UI (port 8888) for copying dumps, uploading/downloading files, and launching payloads | `2026-12-30` | [Source](https://github.com/owendswang/ps5-web-file-manager/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-web-file-manager_v1.19.elf) |
| **PS5 WebKit Autoloader** | `v0.9.1` | Automated payload loader installer for exploited PS5 consoles (FW 3.00-13.60) | `2026-12-29` | [Source](https://github.com/itsPLK/ps5-webkit-autoloader/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-webkit-autoloader_v0.9.1.elf) |
| **PSPackForge-Helper (PS4)** | `v0.5.1` | PSPackForge PS4 companion daemon (port 7773) with built-in yield-safe RPI (:12800) compatibility, HTTP Range Stream & Install, on-console title uninstall, power control, account lookup, cross-mount Delete/Copy with cancel, and SHA-256 verification | `2026-12-28` | [Source](https://pspackforge.com) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/PSPackForge-Helper-PS4_v0.5.1.elf) |
| **PSPackForge-Helper** | `v0.5.1` | PSPackForge companion daemon (port 7773) for HTTP Range Stream & Install, on-console title uninstall, power control, account probing, cross-mount Delete/Copy with cancel, and SHA-256 verification | `2026-12-28` | [Source](https://pspackforge.com) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/PSPackForge-Helper_v0.5.1.elf) |
| **ps5-linux-loader** | `v2.6` | Linux payload implementing HV exploits to run a custom bootloader | `2026-12-28` | [Source](https://github.com/ps5-linux/ps5-linux-loader/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-linux-loader_v2.6.elf) |
| **RecompStore** | `v4.0.3` | Homebrew app store for jailbroken PS5: installs and updates recompiled game ports, emulators, apps, and tools | `2026-12-27` | [Source](https://github.com/elripalda/RecompStore/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/recompstore_v4.0.3.elf) |
| **PS5 Dump Forge** | `v0.7.3` | Converts and edits PS5 game dumps (folders, exFAT, FPKG, archives) with a web UI on port 8095 | `2026-12-27` | [Source](https://github.com/quer3q/ps5-dump-forge/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-dump-forge_v0.7.3.elf) |
| **PrefBar** | `v0.4.2` | On-screen performance overlay: FPS, CPU/GPU usage, temperatures, fan speed, and memory | `2026-12-26` | [Source](https://github.com/X1NONs/PrefBar/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/prefbar_v0.4.2.elf) |
| **kstuff-ng** | `v1.06` | Next-generation kstuff payload for jailbroken PS5 consoles (FW 1.00-13.60) | `2026-12-26` | [Source](https://github.com/EchoStretch/kstuff-ng/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/kstuff-ng_v1.06.elf) |
| **PS5 Medic** | `v0.7.1` | System check-up, plain-language diagnosis, and safe repair app with backup and undo for jailbroken PS5 | `2026-12-25` | [Source](https://github.com/strongt1me/ps5-medic-ui-tool/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-medic_v0.7.1.elf) |
| **ps5-discord-ng** | `1.0.7` | Native Discord Game Base voice chat and Go Live streaming (up to 4K60) on jailbroken PS5 with no PSN required (FW 11.00-13.60) | `2026-12-25` | [Source](https://github.com/geodox/ps5-discord-ng/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-discord-ng_1.0.7.elf) |
| **nexHEN (PS4)** | `v1.50` | Homebrew enabler for jailbroken PS4 consoles with built-in plugins and utilities | `2026-12-25` | [Source](https://github.com/ItsJokerZz/nexHEN/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/nexhen-ps4_v1.50.elf) |
| **nexHEN** | `v1.50` | Homebrew enabler for jailbroken PS5 consoles with built-in plugins and utilities | `2026-12-25` | [Source](https://github.com/ItsJokerZz/nexHEN/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/nexhen_v1.50.elf) |
| **ps5-ddd-bypass** | `v1.0.0` | Bypass the detachable disc drive pairing requirement on PS5 firmware 7.00-13.60 | `2026-12-24` | [Source](https://github.com/Gl0ttis/ps5-ddd-bypass/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-ddd-bypass_v1.0.0.elf) |
| **nanoDNS (PS4)** | `0.4a` | Local DNS proxy server for PS4 | `2026-12-24` | [Source](https://github.com/drakmor/nanoDNS/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/nanodns-ps4_0.4a.elf) |
| **nanoDNS** | `0.4a` | Local DNS proxy server for PS5 | `2026-12-24` | [Source](https://github.com/drakmor/nanoDNS/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/nanodns_0.4a.elf) |
| **ShadowMountPlus** | `1.17beta13b` | Automated background auto-mounter for PS5 game backups from internal or external storage | `2026-12-23` | [Source](https://github.com/drakmor/ShadowMountPlus/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/shadowmountplus_1.17beta13b.elf) |
| **PS5 Themes (Stop)** | `v2.05` | Cleanly stops the PS5 Themes overlay daemon and restores the stock PS5 home screen | `2026-12-17` | [Source](https://github.com/Blaze414/ps5-theme/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-theme-stop_v2.05.elf) |
| **PS5 Themes** | `v2.05` | Custom read-only home-screen themes (backgrounds, icons, sounds, fonts, and home music) with web UI | `2026-12-17` | [Source](https://github.com/Blaze414/ps5-theme/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-theme_v2.05.elf) |
| **ftpsrv** | `v0.23` | An FTP server payload for jailbroken PS5s | `2026-12-16` | [Source](https://github.com/ps5-payload-dev/ftpsrv/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ftpsrv_v0.23.elf) |
| **PS5 Sync Clock (Auto)** | `v1.0.2` | Background daemon that automatically syncs the PS5 system clock via NTP at startup and after rest mode | `2026-12-08` | [Source](https://github.com/Zubastic/PS5-Sync-Clock/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-sync-clock-auto_v1.0.2.elf) |
| **PS5 Sync Clock** | `v1.0.2` | Web UI (port 5915) for manual NTP system clock sync and SRTC diagnostics on PS5 consoles with dead CMOS batteries | `2026-12-08` | [Source](https://github.com/Zubastic/PS5-Sync-Clock/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-sync-clock_v1.0.2.elf) |
| **PS5SX3 Installer (Fast)** | `TB24.1` | Speed-optimized build installer and auto-updater for PS5SX3 (RPCS3 PS3 emulator for PS5), compiled for higher performance; tracks the fast update channel | `2026-12-06` | [Source](https://ps5sx3-updates.ps5sx2.workers.dev/latest-fast.json) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5sx3-installer-fast_TB24.1.elf) |
| **PS5SX3 Installer** | `TB24.1` | Standard build installer and auto-updater for PS5SX3 (RPCS3 PS3 emulator for PS5); run to install or switch back from the Fast build | `2026-12-06` | [Source](https://ps5sx3-updates.ps5sx2.workers.dev/latest.json) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5sx3-installer_TB24.1.elf) |
| **PS5 Backup Center** | `v3.3.0` | Back up, compare, sync, and install PS5 games, saves, apps, and DLC across PS5s, USB, NAS, and browser | `2026-12-05` | [Source](https://github.com/consolecenterstudio/ps5-backup-center/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-backup-center_v3.3.0.elf) |
| **Tailscale** | `v0.7.6` | Tailscale for jailbroken PS5: reach your console over your tailnet for Remote Play or Moonlight/Sunshine | `2026-12-02` | [Source](https://github.com/holdmysocks/ps5-tailscale/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-tailscale_v0.7.6.elf) |
| **PS5SX2 Installer** | `vk-285-355` | Installer and auto-updater payload for PS5SX2 (native Vulkan PCSX2 port for PS5) | `2026-11-29` | [Source](https://github.com/Swordpdf/PS5SX2/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5sx2-installer_vk-285-355.elf) |
| **PS5SX2 Helper** | `vk-285-355` | Runtime helper payload for PS5SX2 (native Vulkan PCSX2 port); pair with PS5SX2 Installer in Autoload | `2026-11-29` | [Source](https://github.com/Swordpdf/PS5SX2/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5sx2-helper_vk-285-355.elf) |
| **NoUpdate** | `v1.0.0` | Removes 'Update Required' launch restrictions across installed PS5 games automatically | `2026-11-22` | [Source](https://github.com/zerodayofficial/NoUpdate/releases) | [Download `.elf`](https://github.com/enyutech/ps5-payload-repo/releases/download/payloads-mirror/noupdate_v1.0.0.elf) |
| **GT7Patcher** | `0.41` | Runtime patcher for Gran Turismo 7 (PPSA01317 01.710.000) on PS5 with offline mode, DLC unlock, credit editor, and web UI on port 7210 | `2026-11-22` | [Source](https://github.com/jimnastic89/gt7patcher/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/gt7patcher_0.41.elf) |
| **elfldr** | `v0.28` | An ELF loader for jailbroken PS5s that accepts payloads on port 9021 | `2026-11-19` | [Source](https://github.com/ps5-payload-dev/elfldr/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/elfldr_v0.28.elf) |
| **Transmission PS5** | `0.4` | The Transmission BitTorrent client as a homebrew payload for jailbroken PS5 | `2026-11-11` | [Source](https://github.com/freefelt/Transmission-PS5/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/transmission-ps5_0.4.elf) |
| **PS5 Thermal Doctor** | `v0.2.3` | Background cooling health monitor comparing fan speed, temperature, and power against console baseline | `2026-11-07` | [Source](https://github.com/Jlozde/PS5-Thermal-Doctor/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-thermal-doctor_v0.2.3.elf) |
| **PS5 Discord RPC** | `v2` | Console-native Discord Rich Presence & Voice Chat daemon with web dashboard (port 6767) | `2026-10-24` | [Source](https://github.com/itsthepoopooman/ps5-discord-rpc/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-discord-rpc_v2.elf) |
| **librespot-ps5** | `v2.0.0` | Background Spotify Connect receiver for jailbroken PS5 (load Kabuki first; requires Spotify Premium) | `2026-10-17` | [Source](https://github.com/stupiditytries/librespot-ps5/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/librespot-ps5_v2.0.0.elf) |
| **Kabuki (librespot-ps5)** | `v2.0.0` | In-game music control overlay (L3 + R3) required by librespot-ps5 v2; load before librespot-ps5.elf | `2026-10-17` | [Source](https://github.com/stupiditytries/librespot-ps5/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/kabuki-ps5_v2.0.0.elf) |
| **PS5 App Dumper** | `v2.10` | Dumps PS5 games and apps from pfsmnt to USB storage with a web UI (port 8081), batch queue, and live progress | `2026-10-03` | [Source](https://github.com/EchoStretch/ps5-app-dumper/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps5-app-dumper_v2.10.elf) |
| **NP Fake Signin** | `v1.4` | Fakes PSN sign-in for the foreground offline-activated PS5 user by writing NP files and patching registry/ShellCore state | `2026-10-02` | [Source](https://git.etawen.dev/earthonion/np-fake-signin/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/np-fake-signin_v1.4.elf) |
| **PS Play** | `2.1` | All-in-one PS5 media hub with DLNA receiver/browser, Stremio client, IPTV/Live TV, and USB playback | `2026-08-14` | [Source](https://github.com/MounirHero/PS-Play/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/ps-play_2.1.elf) |
| **websrv** | `v0.34` | A web server for jailbroken PS5s that accepts connections on port 8080 | `2026-08-02` | [Source](https://github.com/ps5-payload-dev/websrv/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/websrv_v0.34.elf) |
| **BackPork** | `0.1` | Lets you sideload system libraries into PS5 games | `2026-04-30` | [Source](https://github.com/BestPig/BackPork/releases) | [Download `.elf`](https://github.com/PSPackForge/ps5-payload-repo/releases/download/payloads-mirror/backpork_0.1.elf) |
<!-- PAYLOADS_END -->

---

## One-Time GitHub Setup

1. **Create a public GitHub repository** (e.g. `enyutech/ps5-payload-repo`) and push this project:
   ```bash
   git remote add origin git@github.com:enyutech/ps5-payload-repo.git
   git add .
   git commit -m "Initial PS5 payload mirror setup"
   git push -u origin main
   ```
2. **Enable GitHub Pages via GitHub Actions:**
   - Open your repo on GitHub → **Settings → Pages**.
   - Under **Build and deployment → Source**, select **GitHub Actions**.
3. **Add to PS5 Payload Manager (`pldmgr`):**
   - Once the initial workflow finishes (~30 seconds), your catalog is live at:
     ```text
     https://enyutech.github.io/ps5-payload-repo/payloads.json
     ```
   - On your PS5 (or `http://<PS5-IP>:8084`), open **Settings → Manage Sources → Add Source**, paste that URL, and click **Add**.

> **Note on GitHub Cron Inactivity:** GitHub automatically pauses scheduled workflows if a repository has zero activity for 60 consecutive days. Any upstream payload update (or clicking **Run workflow** in the **Actions** tab) resets the timer.

---

## Adding & Managing Upstream Payload Sources

Edit [`sources.json`](./sources.json) directly (see [`sources.example.json`](./sources.example.json) for all supported options) or use the zero-dependency CLI helper:

```bash
# Add a standard GitHub or Forgejo/Gitea repository
python3 scripts/manage_sources.py add https://github.com/ps5-payload-dev/elfldr --category "Loaders"

# Add a pre-release .bin payload (like etaHEN)
python3 scripts/manage_sources.py add https://github.com/etaHEN/etaHEN \
  --name "etaHEN" \
  --category "System & Jailbreak" \
  --preferred-ext .bin \
  --include-prereleases

# Add a release packaged inside a .zip file
python3 scripts/manage_sources.py add https://github.com/owner/some-payload \
  --extract-file "payload.elf"

# Add a direct .elf URL (not hosted on GitHub Releases)
python3 scripts/manage_sources.py add https://example.com/payload.elf --direct

# Add a JSON update manifest source (e.g., Cloudflare Workers latest.json)
python3 scripts/manage_sources.py add https://example.com/latest.json \
  --manifest \
  --manifest-url-field zip \
  --manifest-version-field build \
  --manifest-sha256-field sha256 \
  --extract-file "App/Payload.elf"

# List or validate configured sources
python3 scripts/manage_sources.py list
python3 scripts/manage_sources.py validate
```

### Supported `sources.json` Item Fields

| Field | Required | Description |
| :--- | :--- | :--- |
| `id` | Auto | Permanent `[a-z0-9._-]` slot ID. Keep unchanged once published so PS5 Favorites & Autoload stay linked. |
| `name` | Auto | Display name shown in Payload Manager. |
| `source` | Yes* | GitHub or Forgejo/Gitea repo URL (`https://github.com/owner/repo`). |
| `direct_url` | Yes* | Direct `.elf` / `.bin` / `.zip` URL when not using Git releases (*one of `source`, `direct_url`, or `manifest_url` is required). |
| `manifest_url` | Yes* | JSON update manifest URL (e.g. `latest.json`) returning version, download URL, and optional SHA-256. |
| `manifest_url_field` | No | JSON field name in `manifest_url` containing the download URL (defaults to `"url"`). |
| `manifest_version_field` | No | JSON field name in `manifest_url` containing the version/build string (defaults to `"version"`). |
| `manifest_sha256_field` | No | JSON field name in `manifest_url` containing the expected archive/binary SHA-256 (defaults to `"sha256"`). |
| `category` | No | Category badge in Payload Manager (defaults to `"Uncategorized"`). |
| `description` | No | Custom description (auto-populated from GitHub repo description if omitted). |
| `asset_pattern` | No | Case-insensitive regex to select a specific release asset filename. |
| `extract_file` | No | Filename, glob, or regex to extract from `.zip` / `.tar.gz` release archives (single-ELF archives auto-extract). |
| `preferred_ext` | No | `".elf"` (default) or `".bin"`. |
| `include_prereleases` | No | Set `true` to track pre-releases even when stable releases exist (repos with *only* pre-releases auto-fallback). |
| `tag` | No | Pin to a specific rolling release tag (e.g. `"nightly"`). |

---

## Local Testing

No third-party Python packages are required (Python 3.10+ standard library only):

```bash
# Run schema, ID-slug, asset-scoring, and archive-extraction unit tests
python3 -m unittest discover -s tests -v

# Test syncing locally (using upstream direct URLs before pushing to GitHub)
python3 scripts/sync_payloads.py --direct-urls

# Build static GitHub Pages preview in ./site
python3 scripts/sync_payloads.py --build-site-only
```

---

## Commit Signing

- **Local commits:** Always sign manual commits with your hardware GPG key / YubiKey (`commit.gpgsign=true`, e.g. `git commit -S`) so changes to `sources.json`, scripts, and workflows are cryptographically verified under your identity.
- **Automated CI sync commits:** [`.github/workflows/sync.yml`](./.github/workflows/sync.yml) creates catalog and documentation commits via GitHub's GraphQL `createCommitOnBranch` API using `GITHUB_TOKEN`, so GitHub automatically signs them and marks them **Verified** without storing any private signing keys in Actions.

---

## Versioning & Releases (SemVer 2.0.0)

Repository software releases follow [Semantic Versioning 2.0.0](https://semver.org/) starting from `v0.0.1`, tracked in [`VERSION`](./VERSION) and [`CHANGELOG.md`](./CHANGELOG.md):

- **`MAJOR` (`X.0.0`)** — Breaking changes to catalog schema, CLI/workflow behavior, or source config (`BREAKING CHANGE:` / `feat!:` — resets minor & patch to `0`).
- **`MINOR` (`0.Y.0`)** — New backwards-compatible features or new payload integrations (`feat:` — resets patch to `0`).
- **`PATCH` (`0.0.Z`)** — Bug fixes, documentation updates, or internal maintenance (`fix:`, `docs:`, `chore:` — automated `chore(catalog): auto-sync` updates do **not** trigger repository releases).
- **`payloads-mirror` tag** — Remains the dedicated rolling binary mirror (`--latest=false`) used by `payloads.json` URLs.

### Cutting a New Signed Release

```bash
# 1. Preview the recommended SemVer bump from commits since the latest vX.Y.Z tag
python3 scripts/release.py next

# 2. Update VERSION and prepend a new section to CHANGELOG.md (review/edit notes as needed)
python3 scripts/release.py prepare

# 3. Commit with your YubiKey, create a GPG-signed annotated tag, and push
git add VERSION CHANGELOG.md
git commit -S -m "chore(release): prepare vX.Y.Z"
python3 scripts/release.py tag X.Y.Z
git push origin main --follow-tags
```

Pushing a `vX.Y.Z` tag triggers [`.github/workflows/release.yml`](./.github/workflows/release.yml), which validates tests and `VERSION`, extracts the matching section from [`CHANGELOG.md`](./CHANGELOG.md), and publishes the GitHub Release.
