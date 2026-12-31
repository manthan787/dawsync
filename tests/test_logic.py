from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile
import unittest
from urllib.parse import urlsplit
from urllib.request import url2pathname
import wave
import xml.etree.ElementTree as ET

from dawsync import logic
from dawsync.ableton import inspect_set
from dawsync.common import SyncError, sha256
from dawsync.engine import publish, publish_stems, receive
from dawsync.package import create_revision, validate


def silence(path, rate=48000, frames=4800):
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        f.writeframes(bytes(frames * 2))


class LogicTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "Cloud & Sky.logicx"
        self.settings = self.source / "Resources/ProjectInformation.plist"
        self.settings.parent.mkdir(parents=True)
        self.settings.write_bytes(plistlib.dumps({"ActiveVariant": 2}))
        self.alt = self.source / "Alternatives/002"
        self.alt.mkdir(parents=True)
        (self.alt / "ProjectData").write_bytes(b"dummy")
        self.meta = self.alt / "MetaData.plist"
        self.meta.write_bytes(plistlib.dumps(dict(BeatsPerMinute=103.5, SampleRate=48000,
            SongSignatureNumerator=7, SongSignatureDenominator=8), fmt=plistlib.FMT_BINARY))
        self.stems = self.root / "Export"
        self.stems.mkdir()
        self.bass = self.stems / "01 Bass & baritone with chorus and reverb.WAV"
        silence(self.bass)
        silence(self.stems / "reference_main.wav")

    def publish(self):
        return Path(publish_stems(self.source, self.stems, self.root / "shared", "song", data=self.root)["folder"])

    def test_alternatives_and_missing_or_malformed_metadata(self):
        self.settings.unlink()
        self.assertEqual(logic.inspect_project(self.source).alternative, "002")
        shutil.copytree(self.alt, self.alt.with_name("000"))
        with self.assertRaisesRegex(SyncError, "active Logic alternative"):
            logic.inspect_project(self.source)
        self.settings.write_bytes(plistlib.dumps({"ActiveVariant": "002"}))
        self.assertEqual(logic.inspect_project(self.source).alternative, "002")
        self.meta.write_bytes(b"bad")
        with self.assertRaisesRegex(SyncError, "MetaData"):
            logic.inspect_project(self.source)
        self.settings.write_bytes(plistlib.dumps({"ActiveVariant": "../000"}))
        with self.assertRaisesRegex(SyncError, "Invalid active"):
            logic.inspect_project(self.source)

    def test_publish_to_reaper_and_live_with_stable_ids(self):
        original = {p: sha256(p) for p in self.source.rglob("*") if p.is_file()}
        folder = self.publish()
        m = validate(folder)
        self.assertEqual(m["source_daw"], "logic")
        self.assertEqual(m["tempo"], {"bpm": 103.5, "numerator": 7, "denominator": 8})
        self.assertIn("TEMPO 103.5 7 8", (folder / "session.rpp").read_text(encoding="utf-8"))
        self.assertEqual([t["role"] for t in m["tracks"]], ["stem", "reference"])
        self.assertEqual(m["tracks"][0]["name"], self.bass.stem)
        self.assertFalse(any("ProjectData" in x for x in m["files"]))
        returned = receive(folder, None, data=self.root / "bandmate")
        self.assertEqual(inspect_set(returned).bpm, 103.5)
        silence(self.stems / "00 Piano.wav")
        result = validate(self.publish())
        self.assertEqual(result["parent_revision"], m["revision_id"])
        self.assertEqual(result["tracks"][1]["id"], m["tracks"][0]["id"])
        self.assertEqual(original, {p: sha256(p) for p in self.source.rglob("*") if p.is_file()})

    def test_requires_separate_aligned_exports(self):
        with self.assertRaisesRegex(SyncError, "exported WAV"):
            publish(self.source, self.root, "song")
        with self.assertRaisesRegex(SyncError, "outside"):
            publish_stems(self.source, self.alt, self.root, "song", data=self.root)
        silence(self.bass, rate=44100)
        with self.assertRaisesRegex(SyncError, "sample rate"):
            self.publish()
        silence(self.bass, frames=4799)
        with self.assertRaisesRegex(SyncError, "identical lengths"):
            self.publish()
        self.assertFalse(list((self.root / "shared").rglob("manifest.json")))

    def test_logic_xml_return_uses_verified_local_audio_and_separate_lanes(self):
        folder = create_revision(self.root, project_id="song", project_name="A & B", source_daw="reaper",
            sources=[dict(id="a", name='A < B & "C"', path=self.bass),
                     dict(id="b", name="Mix", path=self.bass, role="reference")],
            markers=[dict(index=1, name="Intro", seconds=.05)], bpm=95, numerator=3)
        data = self.root / "client #1"
        result = receive(folder, None, target="logic", data=data)
        xml = ET.parse(result)
        self.assertIn("95 BPM, 3/4", xml.find("project").get("name"))
        self.assertEqual(xml.find(".//marker").get("start"), "2400/48000s")
        clips = xml.findall(".//asset-clip")
        self.assertEqual([c.get("lane") for c in clips], ["-1", "-2"])
        self.assertEqual([c.get("enabled") for c in clips], ["1", "0"])
        self.assertTrue(all(c.get("offset") == "0s" and c.get("duration") == "4800/48000s" for c in clips))
        for asset in xml.findall(".//asset"):
            local = Path(url2pathname(urlsplit(asset.get("src")).path))
            self.assertTrue(local.is_relative_to(result.parent))
            self.assertEqual(sha256(local), sha256(self.bass))
        dtd = Path("/Applications/Logic Pro.app/Contents/Frameworks/Logic.framework/Versions/A/Resources/FinalCutProX_DTD_v1.8.dtd")
        if dtd.is_file() and shutil.which("xmllint"):
            subprocess.run(["xmllint", "--noout", "--dtdvalid", dtd.as_uri(), str(result)], check=True)
        self.assertEqual(receive(folder, None, target="logic", data=data), result)
        with self.assertRaisesRegex(SyncError, "already exists"):
            logic.import_revision(folder, data / "returns")
        with self.assertRaisesRegex(SyncError, "different project"):
            receive(folder, None, target="logic", data=data, expected_project="other")
        (folder / validate(folder)["tracks"][0]["file"]).unlink()
        with self.assertRaisesRegex(SyncError, "unmodified"):
            receive(folder, None, target="logic", data=data)
