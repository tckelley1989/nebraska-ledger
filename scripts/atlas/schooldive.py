"""School spending since 2014, in each district's situation: release one, spending only.

Reads the bundle's school_dive*.csv, built by the pipeline's analysis/school_spending under the methods fixed in
school_dive_methods.md before any result was computed. Every sentence is computed from those files. No results
measures (test scores, graduation) appear in this release.
"""

from __future__ import annotations

import csv
import json
import re
import statistics as st
from collections import defaultdict
from html import escape

import markdown
from markupsafe import Markup

from .data import BUNDLE
from .statewide import DESK, PHONE, change_bars, line_chart, money, sy

FILES = ("school_dive.csv", "school_dive_categories.csv", "school_dive_decomposition.csv", "school_dive_peers.csv",
         "school_dive_peer_values.csv", "school_dive_methods.md")
DOWNLOADS = {
    "school_dive.csv": "Each school system's operating spending per student, 2014-15 to 2024-25, in 2024-25 dollars by two deflators, with need programs, teacher pay and staffing from 2018-19. Reorganized systems are one line in every year.",
    "school_dive_categories.csv": "Each school system's operating spending by category, per student, 2018-19 to 2024-25, in 2024-25 dollars.",
    "school_dive_decomposition.csv": "Each school system's change in spending per student, split into total spending and students, 2014-15 and 2018-19 to 2024-25.",
    "school_dive_peers.csv": "Each school system's 15 most similar systems on fall 2019 values, with distances.",
    "school_dive_peer_values.csv": "The fall 2019 values the peers are matched on: students, students per square mile, child poverty, English learner share and county type.",
}
CATS = [("regular_instruction", "Regular instruction"), ("special_education", "Special education"),
        ("student_support", "Student support"), ("instructional_support", "Instructional support"),
        ("district_administration", "District administration"), ("school_administration", "School administration"),
        ("business_services", "Business and central services"), ("buildings", "Buildings: operation and upkeep"),
        ("transportation", "Transportation"), ("other", "Transfers and other")]
FIRST, DETAIL, LAST = 2014, 2018, 2024
SIZES = [(0, 250, "Under 250 students"), (250, 1000, "250 to 999"), (1000, 5000, "1,000 to 4,999"),
         (5000, 10 ** 9, "5,000 or more")]


def available() -> bool:
    return all((BUNDLE / f).exists() for f in FILES)


def downloads():
    return {n: d for n, d in DOWNLOADS.items() if (BUNDLE / n).exists()}


def _csv(name):
    with open(BUNDLE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _f(x):
    return float(x) if x not in ("", None) else None


def pct(x, d=1):
    return f"{x:.{d}f}%"


def signed(x, fmt=money):
    return ("+" if x >= 0 else "−") + fmt(abs(x))


class Dive:
    def __init__(self, names: dict[str, str]):
        self.rows = _csv("school_dive.csv")
        self.cats = _csv("school_dive_categories.csv")
        self.dec = _csv("school_dive_decomposition.csv")
        self.peers = defaultdict(list)
        for r in _csv("school_dive_peers.csv"):
            self.peers[r["system"]].append((int(r["rank"]), r["peer"], float(r["distance"])))
        self.P = {(r["system"], int(r["year"])): r for r in self.rows}
        self.systems = sorted({r["system"] for r in self.rows})
        self.name = {s: self._name(s, names) for s in self.systems}

    def _name(self, s, names):
        r = self.P[(s, LAST)]
        if "+" in s or r["name"] != s:
            return r["name"]
        return names.get(s, s)

    def val(self, s, y, k):
        r = self.P.get((s, y))
        return _f(r[k]) if r else None

    # --- statewide -----------------------------------------------------------------------------------------
    def state(self):
        T = defaultdict(lambda: defaultdict(float))
        for r in self.rows:
            y = int(r["year"])
            stu = float(r["students"])
            T[y]["students"] += stu
            T[y]["real"] += float(r["operating"]) * float(r["cpi"])
            T[y]["eci"] += float(r["operating"]) * float(r["eci"])
            if y >= DETAIL:
                T[y]["need"] += float(r["need_programs"]) * float(r["cpi"])
                if r["teacher_fte"] and r["salary_x_fte"]:
                    T[y]["fte"] += float(r["teacher_fte"])
                    T[y]["fte_students"] += stu
                    T[y]["salary_x_fte"] += float(r["salary_x_fte"]) * float(r["cpi"])
                T[y]["salaries"] += float(r["teacher_salaries"]) * float(r["cpi"])
                T[y]["benefits"] += float(r["teacher_benefits"]) * float(r["cpi"])
        for r in self.cats:
            y = int(r["year"])
            T[y]["cat_" + r["category"]] += float(r["amount"]) * float(r["cpi"])
        return T

    def page(self):
        T = self.state()
        ys = list(range(FIRST, LAST + 1))
        labels = [sy(y) if i % 2 == 0 else "" for i, y in enumerate(ys)]   # every other school year, so labels never collide
        ps = lambda k, y: T[y][k] / T[y]["students"]
        secs = []

        # 1. per student, two deflators
        a, b = ps("real", FIRST), ps("real", LAST)
        ae, be = ps("eci", FIRST), ps("eci", LAST)
        lead = (f"Nebraska's {len(self.systems)} school systems spent {money(b)} per student on operations in {sy(LAST)}. "
                f"In the same dollars that is {money(abs(b - a))} {'more' if b >= a else 'less'} than in {sy(FIRST)}, "
                f"{pct(abs(100 * (b / a - 1)))} {'up' if b >= a else 'down'} after consumer prices. Measured against what "
                f"school employees' pay and benefits cost, the change is {pct(abs(100 * (be / ae - 1)))} "
                f"{'up' if be >= ae else 'down'}.")
        tick = lambda v: f"${v / 1000:.1f}K"
        series = [("Consumer prices", [ps("real", y) for y in ys], False),
                  ("School pay costs", [ps("eci", y) for y in ys], True)]
        title = f"Operating spending per student, {sy(FIRST)} to {sy(LAST)}, 2024-25 dollars"
        secs.append(dict(id="per-student", title="Per student, after inflation", lead=lead,
                         desk=Markup(line_chart(labels, series, DESK, tick, title)),
                         phone=Markup(line_chart([sy(y) if i in (0, 4) or y == LAST else "" for i, y in enumerate(ys)], series, PHONE, tick, title)),
                         note=(f"Operating spending is the General Fund's adjusted current expense, divided by fall "
                               f"membership. {sy(FIRST)} to {sy(DETAIL - 1)} use NDE's published total. From {sy(DETAIL)} "
                               f"it is rebuilt from each system's expense lines under NDE's 2024-25 definition. Consumer "
                               f"prices are the Midwest CPI-U; school pay and benefits are BLS's Employment Cost Index for "
                               f"state and local elementary and secondary schools. Source: NDE Annual Financial Reports and "
                               f"Education Profile.")))

        # 2. more money or fewer students
        dec = [r for r in self.dec if int(r["start"]) == FIRST]
        up = [r for r in dec if float(r["change"]) > 0]
        by_students = [r for r in up if float(r["from_students"]) > float(r["from_total"])]
        fewer = [r for r in dec if float(r["students_end"]) < float(r["students_start"])]
        rows = []
        for lo, hi, lab in SIZES:
            g = [r for r in dec if lo <= float(r["students_start"]) < hi]
            gu = [r for r in g if float(r["change"]) > 0]
            gs = [r for r in gu if float(r["from_students"]) > float(r["from_total"])]
            med = st.median(float(r["change_pct"]) for r in g) if g else 0
            rows.append([lab, f"{len(g)}", signed(med, lambda v: pct(v)), f"{len(gu)}", f"{len(gs)}",
                         f"{sum(float(r['students_end']) < float(r['students_start']) for r in g)}"])
        sd = sum(float(r["from_students"]) for r in dec)
        lead = (f"Spending per student rises when a system spends more or when it has fewer students. Since {sy(FIRST)}, "
                f"{len(up)} of {len(dec)} systems spend more per student after consumer prices. In {len(by_students)} of "
                f"those, falling enrollment did more of the work than added spending. {len(fewer)} systems have fewer "
                f"students than in {sy(FIRST)}, and most of them are small.")
        secs.append(dict(id="students", title="More money, or fewer students", lead=lead, table=dict(
            head=[f"Students, {sy(FIRST)}", "Systems", "Median change", "Spend more",
                  "Mostly from fewer students", "Lost students"], rows=rows),
            note=("Each system's change in operating spending per student after consumer prices is split into the change "
                  "in its total spending and the change in its students, by their shares of the change in logs. "
                  "The split for every system is in the download.")))

        # 3. where the dollar went, 2018-19 to 2024-25
        ch = lambda k: ps(k, LAST) - ps(k, DETAIL)
        bars = [(lab, ch("cat_" + k)) for k, lab in CATS] + [("All operating spending", ps("real", LAST) - ps("real", DETAIL))]
        top = sorted(((lab, ch("cat_" + k)) for k, lab in CATS), key=lambda x: -x[1])
        need0, need1 = ps("need", DETAIL), ps("need", LAST)
        lead = (f"From {sy(DETAIL)} to {sy(LAST)}, operating spending per student moved {signed(bars[-1][1])} after "
                f"consumer prices. {top[0][0]} rose most, {signed(top[0][1])} per student. "
                f"{top[-1][0]} moved {signed(top[-1][1])}. Need programs (special education, English learners and "
                f"poverty programs) went from {money(need0)} to {money(need1)} per student, "
                f"{pct(100 * T[LAST]['need'] / T[LAST]['real'])} of operating spending in {sy(LAST)}.")
        title = f"Change in operating spending per student by category, {sy(DETAIL)} to {sy(LAST)}, 2024-25 dollars"
        secs.append(dict(id="mix", title="Where the dollar went", lead=lead,
                         desk=Markup(change_bars(bars, DESK, title)), phone=Markup(change_bars(bars, PHONE, title)),
                         note=(f"Categories follow NDE's functions, with special education matched first. Line detail "
                               f"on NDE's current account numbering starts in {sy(DETAIL)}.")))

        # 4. teachers
        sal = lambda y: T[y]["salary_x_fte"] / T[y]["fte"]
        per100 = lambda y: 100 * T[y]["fte"] / T[y]["fte_students"]
        lead = (f"The average teacher salary went from {money(sal(DETAIL))} in {sy(DETAIL)} to {money(sal(LAST))} in "
                f"{sy(LAST)}, in 2024-25 dollars, {pct(abs(100 * (sal(LAST) / sal(DETAIL) - 1)))} "
                f"{'up' if sal(LAST) >= sal(DETAIL) else 'down'}. Systems employed {per100(DETAIL):.2f} teachers per 100 "
                f"students in {sy(DETAIL)} and {per100(LAST):.2f} in {sy(LAST)}. Teacher salaries per student moved "
                f"{signed(ps('salaries', LAST) - ps('salaries', DETAIL))}, and teacher benefits "
                f"{signed(ps('benefits', LAST) - ps('benefits', DETAIL))}.")
        rows = [[sy(y), money(sal(y)), f"{per100(y):.2f}", money(ps("salaries", y)), money(ps("benefits", y))]
                for y in range(DETAIL, LAST + 1)]
        secs.append(dict(id="teachers", title="Teacher pay or more teachers", lead=lead, table=dict(
            head=["Year", "Average salary", "Teachers per 100 students", "Salaries per student",
                  "Benefits per student"], rows=rows),
            note=("Average salary and teacher FTE from the Education Profile; salaries and benefits per student from "
                  "instruction expense lines, 2024-25 dollars by consumer prices. Salary lines also include stipends "
                  "and substitutes, so they run above average salary times teachers. The gap is in the download.")))

        # 5. same situation, different spending
        rel = self.relative()
        bins = [(0, .8, "Under 80%"), (.8, .9, "80 to 89%"), (.9, 1.0, "90 to 99%"), (1.0, 1.1, "100 to 109%"),
                (1.1, 1.2, "110 to 119%"), (1.2, 9, "120% or more")]
        counts = [(lab, sum(lo <= v < hi for v in rel.values())) for lo, hi, lab in bins]
        within = sum(.9 <= v < 1.1 for v in rel.values())
        lead = (f"Each system is set beside the 15 systems most like it in fall 2019: size, students per square mile, "
                f"child poverty, English learners and metro or rural county. In {sy(LAST)}, {within} of {len(rel)} "
                f"systems spent within 10% of their peers' median per student. The rest spread from "
                f"{pct(100 * min(rel.values()), 0)} to {pct(100 * max(rel.values()), 0)} of it.")
        secs.append(dict(id="peers", title="Same situation, different spending", lead=lead,
                         desk=Markup(count_bars(counts, DESK)), phone=Markup(count_bars(counts, PHONE)),
                         note=(f"Spending per student in {sy(LAST)} as a share of the median of the system's 15 peers. "
                               f"Peers are fixed on fall 2019 values and never use spending. The peer rule is on the "
                               f"Methods page.")))
        return dict(secs=secs, lookup=Markup(json.dumps(self.lookup(), separators=(",", ":"))),
                    n=len(self.systems), first=sy(FIRST), last=sy(LAST))

    def relative(self, y=LAST):
        out = {}
        for s in self.systems:
            mine = self.val(s, y, "per_student_real")
            pv = [self.val(p, y, "per_student_real") for _, p, _ in self.peers[s]]
            out[s] = mine / st.median(pv)
        return out

    def lookup(self):
        ys = list(range(FIRST, LAST + 1))
        cat = defaultdict(dict)
        for r in self.cats:
            if int(r["year"]) == LAST:
                cat[r["system"]][r["category"]] = round(float(r["per_student_real"]))
        dec = {(r["system"], int(r["start"])): r for r in self.dec}
        out = {}
        for s in self.systems:
            d14, d18 = dec.get((s, FIRST)), dec.get((s, DETAIL))
            out[s] = dict(
                n=self.name[s],
                y=[round(self.val(s, y, "per_student_real")) for y in ys],
                st=[int(float(self.val(s, y, "students"))) for y in ys],
                c=[cat[s].get(k, 0) for k, _ in CATS],
                p=[[p, round(dist, 2)] for _, p, dist in sorted(self.peers[s])],
                d=[round(float(d14[k])) for k in ("change", "from_total", "from_students")] if d14 else None,
                d18=[round(float(d18[k])) for k in ("change", "from_total", "from_students")] if d18 else None,
                t=[round(self.val(s, y, "avg_salary_real") or 0) for y in (DETAIL, LAST)],
                t100=[round(self.val(s, y, "teachers_per_100") or 0, 2) for y in (DETAIL, LAST)],
                link=("system/" + s + ".html") if "+" not in s else None)
        return dict(years=[sy(y) for y in ys], cats=[lab for _, lab in CATS], detail=DETAIL - FIRST, sys=out)


def count_bars(counts, W):
    """Systems by spending relative to their peers' median: one bar per band, its count printed on it."""
    phone = W < 500
    n = len(counts)
    L, R, T, B = (10, 10, 18, 46) if phone else (20, 20, 18, 40)
    H = 210 if phone else 230
    bw = (W - L - R) / n
    mx = max(c for _, c in counts) or 1
    s = [f'<svg class="dchart" viewBox="0 0 {W} {H}" role="img" aria-label="Systems by spending per student relative to their peers">']
    for i, (lab, c) in enumerate(counts):
        h = (H - T - B) * c / mx
        x = L + i * bw + 4
        y = H - B - h
        s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw - 8:.1f}" height="{h:.1f}" fill="var(--state)"/>'
                 f'<text x="{x + (bw - 8) / 2:.1f}" y="{y - 5:.1f}" text-anchor="middle" font-size="12.5" font-weight="700" fill="var(--ink)">{c}</text>')
        words = lab.split(" ", 1) if phone and " " in lab else [lab]
        for k, wd in enumerate(words):
            s.append(f'<text x="{x + (bw - 8) / 2:.1f}" y="{H - B + 16 + k * 14:.1f}" text-anchor="middle" font-size="{11 if phone else 12}" fill="var(--sub)">{escape(wd)}</text>')
    s.append(f'<line x1="{L}" x2="{W - R}" y1="{H - B}" y2="{H - B}" stroke="var(--ink)"/></svg>')
    return "".join(s)


def methods_html():
    """The methods note as written before any result, for the Methods page."""
    text = (BUNDLE / "school_dive_methods.md").read_text(encoding="utf-8")
    body = text.split("\n", 1)[1]                              # drop the note's own title
    body = re.sub(r"`([^`]+)`", r"\1", body)                   # pipeline paths read as plain text
    body = "\n".join(l for l in body.splitlines() if "author's work" not in l)   # the site names no employer
    html = markdown.markdown(body)
    return Markup(html.replace("<h2>", '<h4 class="mh">').replace("</h2>", "</h4>"))
