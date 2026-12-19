import json

from benchmark.corpus import ROOT, generate
from benchmark.runner import ratio, run


def test_dataset():
    items = generate()
    assert len({i["case_id"] for i in items}) == 120
    assert items == json.loads((ROOT / "corpus.json").read_bytes())
    assert items[:6] == json.loads((ROOT / "golden.json").read_bytes())
    assert ratio(1, 0) is None and ratio(1, 2) == 0.5


def test_golden():
    report = run(True)
    assert report["results"] == run(True)["results"]
    assert report["summary"][5]["effects"] == 0
    assert report["summary"][0]["effects"] == 5
    assert report["summary"][4]["retention"] < report["summary"][5]["retention"]
