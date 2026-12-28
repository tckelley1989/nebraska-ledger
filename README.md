# The Nebraska Ledger

An independent, fact-based site on Nebraska's state budget, the Legislature and local property taxes, built from
public data. A personal project by Tyler Kelley. It is not a product of the Nebraska Department of Education and
draws on nothing from that job.

Live at https://thenebraskaledger.com/ (GitHub Pages from this repo). Until launch the site carries a draft banner and
tells search engines not to index it. Link-preview crawlers are allowed so shared links show their card.

## What's on the site

Navigation is four sections and one tool.

| Section | Pages | What it covers |
|---|---|---|
| Budget | `index.html`, `budget.html`, `next.html`, `moved.html`, `years/` | The General Fund ledger statement, this budget line by line, the 2027 budget stage by stage with past budgets since 2015, how the budget got here, and every year since 1997 |
| Revenue | `revenue.html` | Receipts against the forecast and every revenue bill's effect |
| Spending | `spending.html`, `transfers.html`, `spending/` | Appropriations by department and transfers out to other funds |
| The Legislature | `session.html` | Bills with General Fund effects and the session calendar |
| Local | `local.html`, `local/map.html`, `property-tax.html`, `counties/`, `schools/`, `county/`, `system/` | Property taxes, state credits counted both ways, every taxing system on one map, and a page for each county and school system |
| Balance the Budget | `fix.html` | The reader's own budget, from the same figures |

Findings, the school aid explainer, About and Methods are in the footer.

## How it fits together

| Piece | Where | What it does |
|---|---|---|
| Data pipeline | `nebraska-economy` (private) | Pulls each source, keeps the raw files, builds and audits the data, and pushes the bundle here after each passing run |
| Bundle | `data/bundle/` | The pipeline's output files and their `manifest.json`. Never edited by hand |
| Registry | `registry/` | Indicator labels and sources, crosswalks, glossary terms, the Latest feed (`updates.csv`) and corrections |
| Build | `scripts/build.py`, `scripts/atlas/` | Renders every page from the bundle with Jinja into `_site/` |
| Templates and styles | `templates/`, `design/tokens.css` | One template per page type. Colors and type tokens live only in `tokens.css` |
| Methods | `methods/spec.md` | How each measure is computed. The Methods page is built from it |
| Tests | `tests/` | Must pass before a pull request merges and before every deploy |

## Design rules

- Terracotta means a shortfall in the data and nothing else. Kickers are slate, links are ink.
- Every figure shows an "as of" date, and every chart and table names its source.
- Fact-based copy with plain verbs. No em dashes and no colons in prose.
- Every change is checked at 390px wide as well as desktop.

The full rules are in the `nebraska-ledger-design` skill.

## Build locally

```
pip install -r requirements.txt
python -m pytest -q tests
python scripts/build.py   # writes _site/
```

## Licenses

Code is MIT (`LICENSE`). Text, charts and data are CC BY 4.0 (`LICENSE-CONTENT.md`).
