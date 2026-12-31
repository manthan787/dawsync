# DAWSync

[**Download DAWSync**](https://manthan.io/dawsync/) · [Logic Pro guide](docs/LOGIC.md) · [REAPER setup](docs/WINDOWS.md) · [Build from source](docs/DEVELOPMENT.md)

DAWSync lets bandmates work on the same song in **Ableton Live, Logic Pro and REAPER**. Share aligned audio tracks, tempo and meter through a synced folder. Each handoff gets its own revision, and everyone keeps their original project. Effects, software instruments and automation travel as rendered audio.

> [!IMPORTANT]
> Early preview. Logic Pro, Windows and Linux support starts with **0.2**. Check the version on [GitHub Releases](https://github.com/manthan787/dawsync/releases/latest) or [run the current source](docs/DEVELOPMENT.md). The Mac app is ad-hoc signed and has not been notarized. The Windows installer is unsigned.

![DAWSync desktop showing a Logic Pro profile and three shared revisions using demo data](site/assets/session.png)

## Download

The [download page](https://manthan.io/dawsync/#download) lists files from the latest published release. Each release includes SHA-256 checksums. The 0.2 build targets are listed below.

| Platform | Package | Workflow |
| --- | --- | --- |
| macOS, Apple Silicon or Intel | ZIP, unpack and move DAWSync to Applications | Automated Live 12 Standard export, Logic WAV export and local returns |
| Windows x64 | Per-user setup EXE | Publish exported WAVs, create Live sets, verify revisions and install the REAPER helper |
| Linux x86-64 | Debian package or portable tarball | Verify handoffs, prepare files and use REAPER. Extract the tarball and run `DAWSync/DAWSync` |
| REAPER 7 | Lua helper, also bundled with every generated project | Play, edit and send revisions from a local working copy |

Use a shared folder that everyone can keep available offline. Google Drive for desktop is one option on Mac and Windows. No DAWSync account is required.

## Start in Logic Pro

Choose your saved `.logicx` in **Add project**. Export aligned WAV tracks from Logic, then choose **Publish WAV exports…**. DAWSync reads the saved tempo, meter and sample rate. Incoming revisions become local Final Cut Pro XML sessions with copied audio for import into Logic. Save the result as a new Logic project.

See the [Logic Pro walkthrough](docs/LOGIC.md) for export settings, reference mixes and returns. Logic rendering is manual. Only one constant tempo and meter are supported.

## Join a shared project

To join an existing history in Live or Logic, choose **Join shared project…** and select the revision’s `manifest.json`. Pick your DAW and use the resulting local return. REAPER users can open `session.rpp` directly. Use the bundled action before editing.

## How the round trip works

```mermaid
flowchart LR
  A["Live set"] -->|Rendered tracks| G["Shared revision"]
  L["Logic project"] -->|Exported WAVs| G
  G -->|session.rpp| R["REAPER working copy"]
  R -->|Render on save| V["New revision"]
  V -->|Import| N["New Live set"]
  V -->|FCPXML and WAVs| M["New Logic project"]
```

Every publish creates a new, immutable revision. The app validates the shared files before importing.

## First export from Ableton

On Windows, export aligned WAVs from bar 1 to a dedicated folder. Choose the saved set, shared folder and **Publish WAV exports…**. Use the following steps for automatic rendering on macOS.

1. Save the Live set and stop playback or recording.
2. Open DAWSync and choose **Add project**.
3. Select the `.als` file and the band’s shared folder.
4. Choose the render range. A saved loop must start at `1.1.1`; otherwise, turn off **Use saved loop range** to export the complete Arrangement.
5. Set an effect tail long enough for the song's reverbs and delays. Four seconds is the default.
6. Select **Publish to REAPER** and let Live finish the automated export.
7. Wait for Google Drive to finish syncing before sharing or opening the revision on another computer.

macOS may ask for Accessibility and Automation access the first time DAWSync controls Live's export window. Enable DAWSync in **System Settings → Privacy & Security → Accessibility**, then retry the publish. DAWSync leaves save, missing-media, and plugin prompts for you to resolve.

The left sidebar stores a separate profile for each song. Each profile remembers its source set, shared folder, loop choice, effect tail, current working set, and revision history. Automatic sync watches only the selected song and starts disabled whenever DAWSync launches.

## Opening the handoff in REAPER

Open the complete revision folder only after Drive finishes downloading it:

```text
<shared folder>/
  <project-id>/
    revisions/
      <revision-id>/
        session.rpp
        manifest.json
        DAWSync.lua
        codec.lua
        audio/
          t_als_17_bass.wav
          reference_main_main_mix.wav
```

Keep that folder together. The project uses short ASCII filenames and relative media paths so it can move between macOS and Windows without path or filename changes. Track names remain readable inside REAPER, and the provided main mix is muted for reference.

For a quick compatibility check, the bandmate only opens `session.rpp`. For a full round trip, follow the one-time helper setup in [Windows and REAPER setup](docs/WINDOWS.md).

## Bringing a REAPER update back to Live

After the bandmate saves with the helper running, Drive receives a new verified revision. On the Mac:

1. Select the song in DAWSync.
2. Choose **Check for updates**.
3. Select the revision marked **Ready**.
4. Choose **Import selected update**, then **Open Ableton return**.

DAWSync creates a new Ableton set. Returned tracks start at `1.1.1`, use unity gain, have Warp disabled, and contain the printed REAPER edits and processing. The previous Ableton tracks remain in the new set with their outputs disabled, while the original `.als` file remains untouched.

With **Sync saved changes** enabled, DAWSync watches the selected Ableton set and checks Drive periodically. It pauses on errors or simultaneous branches so you can choose which version should continue. It does not merge two people's musical changes automatically.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Publish waits indefinitely | Stop playback and recording in Live, then resolve any open Live dialog. |
| macOS blocks the export controls | Allow DAWSync under **Privacy & Security → Accessibility** and approve Automation access when prompted. |
| Loop export is rejected | Move the saved loop start to `1.1.1`, or export the whole Arrangement. |
| Revision says **Waiting for Drive** | Keep the folder available offline and wait for every file to finish syncing. DAWSync verifies file sizes and checksums. |
| REAPER reports missing media | Open `session.rpp` in place and keep its sibling `audio` folder unchanged. |
| The bandmate's saves do not appear | Run the DAWSync action again after restarting REAPER, save the local working copy, and wait until playback stops. |
| DAWSync shows a separate branch | Two people published from the same parent revision. Select the branch to continue; both versions remain available. |
| A long reverb is cut off | Increase **Effect tail** before the next Ableton publish. The REAPER helper currently adds four seconds on return. |

## Current scope

DAWSync currently supports Arrangement View, constant tempo, constant time signatures such as 3/4, 5/4, 6/8, and 7/8, mono or stereo RIFF WAV up to 192 kHz, top-level buses, separate returns, markers, printed effects and automation, and a muted master reference when included. Tempo or time-signature changes within a song, RF64, multichannel audio, editable MIDI exchange, and translation of plugin parameters are outside this version.

Printed stems are not always an exact decomposition of a mix with nonlinear bus or master processing. Use the included main reference when checking the handoff.

For local storage locations, native builds, CLI commands and the release process, see the [development guide](docs/DEVELOPMENT.md).
