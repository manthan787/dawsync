# DAWSync development guide

The sync engine uses only the Python standard library. The desktop app uses PySide6, and PyInstaller bundles Python, Qt, the REAPER helper, and the sanitized Live schema fixture into a native desktop app.

## Run from source

Clone the repository and run the commands below from its root. Use Python 3.11 or newer. For Windows, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.

```sh
git clone https://github.com/manthan787/dawsync.git
cd dawsync
```

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-desktop.txt
.venv/bin/python -m dawsync.app
```

Run the automated checks with:

```sh
.venv/bin/python -m unittest discover -s tests -v
```

## Build the desktop app

```sh
.venv/bin/python scripts/build.py
```

Build on the target OS. The result is `dist/DAWSync.app` on Mac or the complete `dist/DAWSync/` directory on Windows and Linux. Each build launches the packaged app offscreen with its own test profile, checks the bundled data files and saves `build/smoke-test/smoke.png`.

If the default Xcode toolchain requests license acceptance on a machine that already has the Command Line Tools, run the build with:

```sh
DEVELOPER_DIR=/Library/Developer/CommandLineTools .venv/bin/python scripts/build.py
```

## Publish a release

`dawsync.__version__` is the release version source of truth. PyInstaller and Python package metadata read it automatically.

1. Update `__version__` in `dawsync/__init__.py` and commit the completed release changes.
2. Run the tests and `python scripts/release.py check-tag v<version>`.
3. Create and push an annotated tag, such as `git tag -a v0.2.0 -m "DAWSync 0.2.0"` followed by `git push origin v0.2.0`.
4. Review the [draft on GitHub](https://github.com/manthan787/dawsync/releases) and publish it when ready.

For an untagged rehearsal, use **Actions → Release → Run workflow**. It builds the same packages and uploads the combined `DAWSync-release` artifact for seven days. A manual run never creates a release, even if the selected ref is a tag.

The workflow runs tests on Apple Silicon, Intel Mac, Windows x64 and Linux x86-64. It checks Mac signatures and architecture, installs the Windows setup executable and Debian package, and also produces a Linux tarball. Assembly requires all five desktop packages for the same version before adding the helper ZIP and SHA-256 checksums. Only a matching tag push can create a draft.

## Landing page

Serve `site/` with `python3 -m http.server --directory site`. Changes to this folder on main deploy through GitHub Pages to [manthan.io/dawsync](https://manthan.io/dawsync/). The download list uses the latest published GitHub release and falls back to its release page if the API is unavailable. Keep the filename patterns in `site/app.js` and `scripts/release.py` in sync. Screenshots use fictional profiles and sample data.

## Command-line interface

```sh
python3 -m dawsync.cli inspect /path/to/song.logicx
python3 -m dawsync.cli publish /path/to/song.logicx /path/to/exchange --project-id song-id --stems /path/to/wavs
python3 -m dawsync.cli import /path/to/revision /path/to/local-returns --target logic
python3 -m dawsync.cli inspect /path/to/song.als
python3 -m dawsync.cli prepare /path/to/song.als /path/to/new-job --loop
python3 -m dawsync.cli publish /path/to/song.als /path/to/exchange --project-id song-id
python3 -m dawsync.cli publish-renders /path/to/job /path/to/exchange --project-id song-id
python3 -m dawsync.cli validate /path/to/revision
python3 -m dawsync.cli import /path/to/revision /path/to/local-returns --original /path/to/song.als
```

`publish-renders` can finish a job after manual recovery from an export adapter problem. Rendered WAV files must be in `job/renders`, match the track IDs in `job/plan.json`, and have the requested duration.

## Revision format and integrity

Every song has a persistent project ID. Every revision records a unique ID, source DAW, parent revision, stable track IDs, timing metadata, and a SHA-256 inventory of its files.

Revisions are first staged locally. DAWSync copies `manifest.json` last, but it never assumes that manifest arrival means a Google Drive upload is complete. Consumers verify the presence, size, and checksum of every file before accepting a revision. An existing revision is never overwritten, and altered revision identities are rejected.

No Google Drive API credentials, web server, or hosted service is required. Drive for desktop transports ordinary files between the collaborators' machines.

## Local development data

Settings, revision state, jobs, returns and logs use the following defaults.

- macOS uses `~/Library/Application Support/DAWSync`.
- Windows uses `%LOCALAPPDATA%\DAWSync`.
- Linux uses `$XDG_DATA_HOME/DAWSync` or `~/.local/share/DAWSync`.

Set `DAWSYNC_HOME` to an isolated directory for integration tests or development profiles. The repository excludes real songs, generated audio, local settings, packaged builds, and integration-test output. `fixtures/live12-seed.als` is a sanitized schema fixture with no bundled audio.

## Platform validation

The Live schema fixture was generated with Live 12.4.5. Ableton's project format and accessibility control identifiers can change between Live releases, so both generated sets and UI automation require validation after Live updates.

The Logic tests use synthetic project metadata, WAVs and the FCPXML 1.8 schema when installed. A local import in Logic Pro 13.0.1 placed the silent mono, stereo and reference test regions at bar 1 through bar 9, with the reference muted. For native validation, import the returned XML into a fresh Logic project and check alignment, sample rate and reference mute state. Test REAPER helper behavior inside REAPER on each target OS separately from desktop packaging.
