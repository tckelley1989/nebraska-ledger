"""School spending deep dive (release one): spending only, numbers from the bundle, a lookup for every system."""
import csv
import html
import json
import re
import statistics as st
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"
BUNDLE = ROOT / "data" / "bundle"
sys.path.insert(0, str(ROOT / "scripts"))

from atlas import schooldive  # noqa: E402

pytestmark = pytest.mark.skipif(not schooldive.available(), reason="no school spending files in the bundle yet")


@pytest.fixture(scope="module")
def page():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build.py")], check=True, capture_output=True)
    return (SITE / "school-spending.html").read_text(encoding="utf-8")


def text(t):
    t = re.sub(r"<script.*?</script>", "", t, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


def lookup(t):
    return json.loads(re.search(r"window\.SD=(\{.*?\});</script>", t, flags=re.S).group(1))


def test_release_one_has_no_results_measures(page):
    words = text(page).lower()
    for w in ("graduation", "nscas", " act ", "efficien", "most efficient", "best", "worst", "rank"):
        assert w not in words, w


def test_headline_matches_the_panel(page):
    rows = [r for r in csv.DictReader(open(BUNDLE / "school_dive.csv", encoding="utf-8"))]
    last = max(int(r["year"]) for r in rows)
    money = sum(float(r["operating"]) * float(r["cpi"]) for r in rows if int(r["year"]) == last)
    kids = sum(float(r["students"]) for r in rows if int(r["year"]) == last)
    assert f"${money / kids:,.0f} per student" in text(page)


def test_lookup_covers_every_system_with_15_peers(page):
    D = lookup(page)
    systems = {r["system"] for r in csv.DictReader(open(BUNDLE / "school_dive.csv", encoding="utf-8"))}
    assert set(D["sys"]) == systems
    for code, s in D["sys"].items():
        assert len(s["p"]) == 15, code
        assert code not in [p for p, _ in s["p"]], code
        assert all(p in D["sys"] for p, _ in s["p"]), code
        assert len(s["y"]) == len(D["years"]) == len(s["st"]), code
        assert len(s["c"]) == len(D["cats"]), code


def test_lookup_decomposition_adds_up(page):
    for code, s in lookup(page)["sys"].items():
        for d in (s["d"], s["d18"]):
            if d:
                assert abs(d[0] - d[1] - d[2]) <= 2, code


def test_relative_spending_uses_peer_median():
    dv = schooldive.Dive({})
    rel = dv.relative()
    s = next(iter(rel))
    pv = [dv.val(p, schooldive.LAST, "per_student_real") for _, p, _ in dv.peers[s]]
    assert rel[s] == pytest.approx(dv.val(s, schooldive.LAST, "per_student_real") / st.median(pv))


def test_pages_link_to_the_dive(page):
    for p in ("local.html", "findings.html", "system/28-0001.html"):
        assert "school-spending.html" in (SITE / p).read_text(encoding="utf-8"), p
    methods = (SITE / "methods.html").read_text(encoding="utf-8")
    assert 'id="school-spending"' in methods
    i = methods.index('id="school-spending"')
    section = methods[i:methods.index("</section>", i)]
    assert "author" not in section and "Department of Education" not in section


def test_copy_rules(page):
    words = text(page)
    assert "—" not in words
    assert "?v=" in re.search(r'assets/schooldive\.js[^"]*"', page).group(0)
