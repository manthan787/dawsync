# Using Logic Pro with DAWSync

Start with a saved Logic Pro project on Mac and a shared folder everyone can access offline. Use DAWSync 0.2 or newer on both ends, including the REAPER helper. If you are joining a song someone else started, skip to [Join a shared song](#join-a-shared-song).

## Send a Logic project

1. In Logic, open the alternative you want to share and save it. Use a song with one tempo and one time signature.
2. In DAWSync, choose **Add project** and pick the `.logicx` package. If you saved as a folder, pick the package inside it. Check the displayed BPM, meter and sample rate against Logic. Select your shared folder.
3. In Logic, set a cycle from bar 1 to the end of the song, including space for reverb and delay. Choose **File → Export → All Tracks as Audio Files**. Export WAVs over the same cycle range for every track. Use the project sample rate and turn normalization off. Include the processing you want your bandmates to hear. Use a fresh, empty folder outside the project.
4. Listen to the export. Avoid doubling a bus and its children. If you want a muted reference, bounce the stereo mix over the same range as `reference_main.wav`. Every other WAV in this folder becomes an audible track. Keep filenames stable between exports to preserve track IDs.
5. Choose **Publish WAV exports…** in DAWSync and select that folder. The app checks the sample rates and lengths, then creates a new revision containing the stems, a REAPER session and the helper. Wait for the folder to sync.

DAWSync reads the active alternative’s metadata and fingerprints its ProjectData. It never treats the raw recordings inside a Logic package as an arrangement. Logic renders the audio. Re-export after editing. DAWSync cannot detect a stale export, a misaligned start, tempo or meter changes, or routing decisions from the saved metadata. Logic markers are not extracted.

## Join a shared song

Choose **Join shared project…**, select the shared revision’s `manifest.json` and choose **Logic Pro**. This creates a profile with the same project ID and prepares a local return. For later revisions in the same profile, choose **Check for updates**, select a ready revision and choose **Import selected update**.

## Bring a return into Logic

1. Click **Show Logic return**. The local folder holds `session.fcpxml`, numbered WAVs in `audio/` and a `README.txt` with the tempo, meter and sample rate.
2. Start a fresh project in Logic and set those values. Choose **File → Import → Final Cut Pro XML** and select `session.fcpxml`. [Apple’s import guide](https://support.apple.com/guide/logicpro/lgcp9b2d2456/mac) describes the command. Use the complete feature set if needed.
3. Check the tracks start together at bar 1. The reference is marked disabled in XML. Keep it muted when listening to the stems. If XML import is unavailable, drag the numbered WAVs onto separate tracks at bar 1.
4. Save as a new project and copy the audio into it. FCPXML refers to the local WAVs by absolute URL, so keep the return folder in place. Create the XML on the receiving Mac.
5. In the same DAWSync profile, use **Browse…** beside **Local project** to choose your saved `.logicx`. Export again and publish to continue the existing history.

The return is an interchange file that you import and save in Logic. Instruments, editable plug-ins, automation and original regions remain in the source project.
