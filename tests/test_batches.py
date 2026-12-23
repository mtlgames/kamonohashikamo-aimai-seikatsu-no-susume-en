"""This game's side of tools/batches.py: wrapping, twins, speech tics, appended texts."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402


def entry(jp="あ", speaker="", box="message", key="a"):
    return {"id": key, "speaker": speaker, "box": box, "jp": jp, "en": ""}


def test_wrap_fits_and_is_stable():
    text = "Turn on the light in the room and then come over here to bake some melon bread, maybe."
    done = batches.wrap(entry(), text)
    fit = batches.fitter()
    assert done.replace("[n]", " ") == text and 1 < len(done.split("[n]")) <= 4
    assert all(fit.px("message", line) <= fit.boxes["message"].px for line in done.split("[n]"))
    assert batches.wrap(entry(), done) == done
    assert batches.wrap(entry(box="choice"), text) == text  # a one-line box is never broken


def test_problems():
    assert batches.problems(entry("たべたいかも。", "Kamo"), "I want to eat it, maybe.", []) == []
    assert "missing" in batches.problems(entry("たべたいかも。", "Kamo"), "I want to eat it.", [])[0]
    assert batches.problems(entry("なのも[n]てつだうの～！", "Na"), "I'll help, nano~!", []) == []
    assert batches.problems(entry("[n]たべたい"), "I want to eat it.", [])  # must stay below the last message
    assert batches.problems(entry("$001はいい"), "You are good.", [])  # typed word lost
    assert batches.problems(entry("あ", box="choice"), "Far too long for a choice", [])


def test_split_merge_twins(tmp_path, monkeypatch):
    for name, value in {"ROOT": tmp_path, "TL": tmp_path / "work/tl", "SCRIPT": tmp_path / "script",
                        "GLOSSARY": tmp_path / "glossary.md"}.items():
        monkeypatch.setattr(batches, name, value)
    (tmp_path / "script").mkdir()
    script = tmp_path / "script/s.json"
    script.write_text(json.dumps([entry("はい", "choice", "choice", k) for k in "ab"]
                                 + [entry("はい", "Kamo", "message", "c")]), encoding="utf-8")
    batches.main(["split"])
    batches.main(["split"])
    assert [r[0] for p in batches.existing() for r in batches.read_tsv(p)] == ["a", "c"]
    (batches.TL / "b001.out.tsv").write_text("a\tYes\nc\tYep\n", encoding="utf-8")
    assert batches.main(["merge", "b001"]) == 0
    assert [e["en"] for e in json.loads(script.read_text(encoding="utf-8"))] == ["Yes", "Yes", "Yep"]
    (batches.TL / "b001.out.tsv").write_text("a\tNo\nc\tYep\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        batches.main(["merge", "b001"])  # never replaces English unasked
    assert batches.main(["lint"]) == 0
