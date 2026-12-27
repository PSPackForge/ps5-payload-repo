# Changelog

All notable changes to this repository are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html) starting at `0.0.1`.
Automated catalog sync commits (`chore(catalog): auto-sync ...`) update mirrored payload data on the rolling `payloads-mirror` release and do not create new repository releases.

## [0.14.0] - 2026-12-27

### Added
- Added `zftpd` and `zftpd (PS4)` (`seregonwar/zftpd`) under `Networking & Servers` in `sources.json`.
- Added `PS5 WebKit Autoloader` (`itsPLK/ps5-webkit-autoloader`) under `Loaders` in `sources.json`.

## [0.13.0] - 2026-12-24

### Added
- Added `ps5-ddd-bypass` (`Gl0ttis/ps5-ddd-bypass`) under `System & Jailbreak` in `sources.json` to bypass the detachable disc drive pairing requirement on PS5 firmware 7.00–13.60.

## [0.12.0] - 2026-12-23

### Added
- Added `PSPackForge-Helper (PS4)` (`pspackforge-helper-ps4`) and `nanoDNS (PS4)` (`nanodns-ps4`) under `Networking & Servers` in `sources.json`.

## [0.11.0] - 2026-12-18

### Added
- Added `PSPackForge-Helper` v0.2.0 (`pspackforge-helper`) under `Networking & Servers` in `sources.json` with the official PSPackForge icon.
- Added PSPackForge branding, search/filter/pagination UI, System-first icon theme switcher, GA4 analytics, and VPS deployment for `payloads.pspackforge.com`.

### Fixed
- Fixed mobile horizontal overflow in hero and cards, and enforced `D755,F644` permissions on VPS rsync deploy.

## [0.10.0] - 2026-12-18

### Added
- Added `GT7Patcher` (`jimnastic89/gt7patcher`) under `Games` in `sources.json` with its official icon in `icons.json`.

## [0.9.0] - 2026-12-15

### Added
- Added `ps5-discord-ng` (`geodox/ps5-discord-ng`) under `Networking & Servers` in `sources.json` with icon in `icons.json`.

## [0.8.0] - 2026-12-11

### Added
- Added `PS5 App Dumper` (`EchoStretch/ps5-app-dumper`) under `Files & Saves` in `sources.json` with its official icon in `icons.json`.

## [0.7.0] - 2026-12-11

### Added
- Added `NP Fake Signin` (`https://git.etawen.dev/earthonion/np-fake-signin`) under `System & Jailbreak` in `sources.json` with icon in `icons.json`.

## [0.6.0] - 2026-12-11

### Added
- Added 11 payload entries across 9 new GitHub repositories in `sources.json` with official icons in `icons.json`:
  - `NoUpdate` (`zerodayofficial/NoUpdate`)
  - `PS Play` (`MounirHero/PS-Play`)
  - `librespot-ps5` & `Kabuki (librespot-ps5)` (`stupiditytries/librespot-ps5`)
  - `websrv` (`ps5-payload-dev/websrv`)
  - `ftpsrv` (`ps5-payload-dev/ftpsrv`)
  - `Transmission PS5` (`freefelt/Transmission-PS5`)
  - `PS5 Web File Manager` (`owendswang/ps5-web-file-manager`)
  - `PS5 Sync Clock` & `PS5 Sync Clock (Auto)` (`Zubastic/PS5-Sync-Clock`)
  - `PS5 Dump Forge` (`quer3q/ps5-dump-forge`)

## [0.5.0] - 2026-12-08

### Removed
- Removed the redundant `payloads_v2.json` catalog file, GitHub Pages endpoint, footer link, and generation/sync references (`payloads.json` already uses the v2 object wrapper format).

## [0.4.1] - 2026-12-08

### Changed
- Changed `.github/workflows/sync.yml` cron schedule from `0 */3 * * *` (every 3 hours on `:00`) to `23 * * * *` (every hour at `:23` UTC) to reduce GitHub Actions scheduler drops and catch upstream releases faster.
- Updated `README.md` to reflect the hourly `:23` UTC sync schedule.

## [0.4.0] - 2026-12-06

### Added
- SemVer 2.0.0 versioning and release tooling (`VERSION`, `CHANGELOG.md`, and `scripts/release.py` with `next`, `notes`, `prepare`, and GPG-signed `tag` subcommands).
- Automated GitHub Release workflow (`.github/workflows/release.yml`) triggered by SemVer tags (`vX.Y.Z`) that validates tests and `VERSION`, extracts release notes from `CHANGELOG.md`, and publishes releases.
- Unit tests (`ReleaseSemverTests`) covering SemVer parsing, bump/reset rules, commit classification, and changelog extraction.

### Changed
- Updated `.github/workflows/sync.yml` to create the rolling `payloads-mirror` binary release with `--latest=false` so it never overrides SemVer `Latest` releases.
- Documented SemVer 2.0.0 release management in `README.md`.

## [0.3.0] - 2026-12-06

### Added
- `PS5SX3 Installer (Fast)` (`ps5sx3-installer-fast`) tracking `https://ps5sx3-updates.ps5sx2.workers.dev/latest-fast.json`.

### Changed
- Clarified descriptions between the standard `PS5SX3 Installer` and speed-optimized `PS5SX3 Installer (Fast)` channels in `sources.json`.

## [0.2.0] - 2026-12-06

### Added
- Generic JSON update manifest support (`manifest_url`) in `scripts/sync_payloads.py` and `scripts/manage_sources.py`, with configurable URL, version, date, and SHA-256 field mappings plus archive checksum verification.
- `PS5SX3 Installer` (`ps5sx3-installer`) tracking `https://ps5sx3-updates.ps5sx2.workers.dev/latest.json` with its official `icon0.png` icon.
- GitHub-signed automated CI catalog commits in `.github/workflows/sync.yml` using GitHub's GraphQL `createCommitOnBranch` mutation so automated updates are marked Verified.
- Unit tests for `manifest_url` syncing, unchanged skip handling, SHA-256 mismatch rejection, and source validation.

## [0.1.0] - 2026-12-02

### Added
- Official payload icon fetcher and PS5 WebKit-safe compressor (`scripts/icon_helper.py`), plus official icons in `icons.json`.
- `ps5upload` payload source and `Enyutech Curated Payloads` catalog title.

### Changed
- Enhanced `scripts/catalog.py` icon and catalog metadata handling.

## [0.0.1] - 2026-12-02

### Added
- Initial PS5 Payload Manager (`pldmgr`) automated mirror repository, catalog schema validator (`scripts/catalog.py`), upstream release/archive syncer (`scripts/sync_payloads.py`), source CLI (`scripts/manage_sources.py`), GitHub Actions sync & Pages deployment (`.github/workflows/sync.yml`), unit tests (`tests/test_repo.py`), and documentation (`README.md`, `PAYLOADS.md`).
