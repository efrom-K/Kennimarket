<p align="center">
  <img src="macos/AppIcon.png" alt="Kennimarket icon" width="112" />
</p>

<h1 align="center">Kennimarket</h1>
<p align="center"><strong>AI-assisted commercial real estate research & lead workspace</strong></p>
<p align="center">Local language models · Human-reviewed matching · Structured market intelligence</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white" />
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" />
  <img alt="Local LLM" src="https://img.shields.io/badge/Local%20LLM-LM%20Studio-2A78D6?style=flat-square" />
  <img alt="macOS" src="https://img.shields.io/badge/Desktop-macOS-111111?style=flat-square&logo=apple&logoColor=white" />
  <img alt="Prototype" src="https://img.shields.io/badge/Status-Prototype-DAA520?style=flat-square" />
  <a href="LICENSE"><img alt="All rights reserved" src="https://img.shields.io/badge/License-All%20Rights%20Reserved-555555?style=flat-square" /></a>
</p>

<p align="center"><a href="#overview">Overview</a> · <a href="#workflow">Workflow</a> · <a href="#architecture">Architecture</a> · <a href="#benchmarks--validation">Benchmarks</a> · <a href="#getting-started">Getting started</a> · <a href="README.ru.md">Русский</a></p>

---

## Overview

Kennimarket is a local-first prototype for researching demand for commercial property, especially warehouses and industrial premises in Moscow and the Moscow region. It brings permitted market signals, structured requests, a property inventory and human-reviewed follow-up into one workspace.

Rather than sending raw text to a hosted model, the application is designed around a local, OpenAI-compatible LM Studio endpoint. Classification and extraction use the model; matching and the facts used in draft messages are handled by application code. The operator stays responsible for reviewing results and deciding whether to contact anyone.

| Capability | What it does |
|---|---|
| Demand classification | Distinguishes relevant purchase requests from unrelated or unsuitable signals. |
| Structured requests | Extracts stated property requirements, location, area, budget and constraints; missing information remains unknown. |
| Property matching | Compares a request with the operator's own inventory. |
| Review workspace | Shows source references, buyer type, status, comments and editable draft text. |
| Dashboard | Summarizes the current pipeline and source mix. |
| Inventory | Imports the operator's warehouse catalog from an Excel template. |
| Export | Generates formatted XLSX with links and a flat CSV alternative. |
| Local desktop launcher | Opens the same Streamlit UI in a macOS WebKit window using pywebview. |

### Why these data sources?

The prototype includes adapters for the official Telegram API and 2GIS Catalog API. Only permitted public or business-published information should be processed, in accordance with the applicable source's terms and the operator's legal basis. Website scrapers, anti-bot circumvention and automated outreach are not supported goals of this project.

A public source is not permission to collect or disclose personal information without restriction. Disable sources where collection is not authorized. Keep the database, exported records, session files and API credentials private.

## Workflow

1. **Research:** a configured, authorized source yields a market signal.
2. **Classify:** the local model checks relevance and extracts stated requirements.
3. **Organize:** SQLite keeps source references and avoids repeated processing.
4. **Match:** the operator's inventory is compared with the request.
5. **Review:** the operator inspects the match and any draft before making a decision.
6. **Export:** authorized business records can be exported for further review.

A draft is not an automatically sent message. Where no suitable listed property is found, the application does not fabricate an offer. Prices and property figures in the draft come from the inventory, not from invented model output.

## Architecture

```mermaid
flowchart LR
    A["Authorized source adapters"] --> B["Normalize and filter"]
    B --> C["Local LLM / LM Studio"]
    C --> D["Structured request"]
    D --> E[("SQLite")]
    F["Property inventory"] --> G["Rule-based match"]
    E --> G
    G --> H["Human review"]
    E --> I["Dashboard / XLSX / CSV"]
    H --> I
```

| Layer | Implementation |
|---|---|
| Interface | Streamlit, macOS launcher via pywebview / WebKit |
| Orchestration | Python CLI and background subprocesses |
| Classification | LM Studio, OpenAI-compatible local API |
| Storage | SQLite |
| Source adapters | Telethon and 2GIS Catalog API |
| Export | openpyxl, Python CSV |

### Project layout

```text
Kennimarket/
├── app.py                     # Streamlit workspace
├── desktop.py                 # macOS WebKit launcher
├── cli.py                     # CLI and export
├── Kennimarket.command        # macOS web launcher
├── leadgen/
│   ├── config.py              # environment configuration
│   ├── db.py                  # storage and deduplication
│   ├── llm.py                 # local model client
│   ├── pipeline.py            # orchestration
│   ├── triage.py              # request extraction / property matching
│   └── sources/               # source adapters
├── macos/                     # app icon and launcher builder
├── requirements.txt
├── .env.example
└── LICENSE
```

## Benchmarks & validation

Historical experiment documented by the project: 48 manually labelled messages, Apple M2 with 8 GB RAM. These are small-sample historical results, not an independent benchmark or a guarantee of production accuracy.

| Model / prompt | Reported precision | Recall | Approx. processing time |
|---|---:|---:|---:|
| Qwen 2.5 3B Instruct, previous prompt | 0.92 | 0.71 | 3 s/message |
| Qwen 3 4B Instruct, previous prompt | 0.82 | 1.00 | 6 s/message |
| **Qwen 3 4B Instruct 2507, revised prompt** | **0.94** | **0.94** | **9 s/message** |

The revised prompt separates purchase intent, object fit and region. The final acceptance decision is made in code. The larger Bonsai 27B experiment did not complete on that 8 GB machine because of memory pressure.

**Validation status:** database initialization, insertion/deduplication, JSON parsing and real local LM Studio calls were reported tested during the original development. The original documentation explicitly did not confirm the live 2GIS response format or Telegram authentication. This documentation refresh does not claim a new end-to-end live test.

## Getting started

This repository is public for viewing. Use and deployment of the original project require permission under [LICENSE](LICENSE). The following describes the existing development setup for authorized operators.

### Prerequisites

- Python 3 and a virtual environment.
- LM Studio with a downloaded compatible model; the example configuration targets `qwen3-4b-instruct-2507`.
- Authorized API access for any enabled source.
- macOS for the bundled desktop launcher; the browser-based interface is provided by Streamlit.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure `LM_STUDIO_BASE_URL` (default local API endpoint) and `LM_STUDIO_MODEL`. Enable only permitted sources and provide their authorized credentials locally. Do not commit `.env` or session files.

```bash
python3 cli.py init-db
streamlit run app.py
```

The desktop builder is [macos/build_app.sh](macos/build_app.sh); it creates a thin launcher for the project rather than a standalone signed installer. The script replaces an existing Kennimarket app at its destination. Review it before running. The web launcher uses port 8501 by default; the native wrapper uses 8502.

### Local workspace commands

```bash
python3 cli.py --help
python3 cli.py stats
python3 cli.py export --out leads.xlsx
```

Exports may contain confidential records. Use them only for the authorized purpose and keep them outside the public repository.

## Limitations

- Prototype rather than a hardened multi-user CRM.
- AI output can be wrong or incomplete; validate every result.
- Source API compatibility, permissions and quotas must be verified in the operator's environment.
- The model requires local compute and memory; performance depends on hardware and model settings.
- No promise of automatic sending, production uptime, completeness of market coverage or guaranteed conversion.
- No claim of support for prohibited scraping, anti-bot bypass or collection of private data.

## License & contact

**All rights reserved.** Public visibility does not grant permission to use, reproduce, modify, distribute or deploy the original project beyond rights allowed by applicable law or GitHub's terms. See [LICENSE](LICENSE) for the full notice and third-party rights.

For licensing or collaboration, contact [efrom-K](https://github.com/efrom-K). For responsible vulnerability reporting, see [SECURITY.md](SECURITY.md).

## Cross-sector Lead Studio
In the sidebar, open **Универсальный поиск**. Describe a desired buyer, seller, tenant or owner.
Try the demo, enter a record manually, or load an authorized UTF-8 CSV/JSONL export:
required fields `title,text`; optional `url,source`.
Lexical mode matches word fragments, not intent. Semantic mode returns a verdict, short reason and exact
quotation checked against the listing. Unsupported answers require manual review. Duplicate text/URLs
are suppressed within a batch. Select reviewed rows before downloading the CSV.

Set `STUDIO_MODEL` to an installed model ID and `STUDIO_LOCAL_URL` to a loopback endpoint ending in
`/v1` (default: `http://127.0.0.1:1234/v1`). The server must support JSON Schema structured output.
An authorized local forwarding endpoint can serve a model on another computer. Limits: 2 MB,
100 records, 20 unique records per semantic batch. Studio never fetches listing URLs or sends messages.
Session results stay separate from the legacy warehouse database.

**Validation.** `python -m unittest discover -s tests -v` checks parsing, guarded matching, opt-in export,
and the Streamlit page. Run `python tests/model_smoke.py MODEL http://127.0.0.1:1234/v1` for the
optional real-model smoke test. Qwen3.5 9B (Q4_K_M, 4K context, RTX 3060 12 GB) matched the expected
verdict on 10 development examples and 6 fresh synthetic examples, in 0.96–1.64 seconds per listing
after loading. This is a pipeline check, not a production accuracy estimate. Real-world validation
on representative authorized data is still needed. Explicit claims of ownership need human verification.

### Local training catalog
The **Учебный каталог** page is a deterministic, synthetic demo with 10 cards across
property, equipment and services. Try category and word filters, next/previous page,
open a detail card and manually add it to a shortlist. Then analyze only your shortlist
with lexical matching or the local model; duplicate records are removed and CSV export
requires explicit review. Qwen receives text from the chosen cards, not browser controls.
This demo contains no external links, site integrations, browser drivers or network
navigation. It is not a scraper.

### Information relevance mode and A/B smoke test

For a non-commercial search, choose **Информационный поиск** as the desired side.
The model evaluates the supplied title and snippet without requiring a buyer/seller role.
The operator can also choose a transaction side explicitly; a conservative leading-role
parser distinguishes the actor being sought from the counterparty. Owner-only searches
require an explicit self-claim rather than a broker's assertion of access to an owner.

Run `python tests/relevance_smoke.py MODEL http://127.0.0.1:1234/v1` for the frozen fixture set.
It contains 6 short, original paraphrases of official Rust, Python and Linux documentation
search results collected manually, with their source URLs, and 12 fictional commerce cases.
On the ASRock RTX 3060, Qwen3.5 9B (Q4_K_M, 4K context):
the previous classifier (098acd5) classified 0/6 documentation and 12/12 commerce records
correctly; the revised classifier classified 6/6 and 12/12 correctly. All 18 results
had evidence excerpts and no false positive matches within this small test.
Median inference latency was 1.21 s for documentation and 1.15 s for commerce.
This is a fixed offline relevance test, not a crawler or an estimate of real-world
search accuracy. URLs are references only; Kennimarket does not retrieve them.

### Rental comparison: structured criteria and costs

Open **Сравнение аренды**. Start with the fictional example or import an authorized
CSV using the downloadable template. Set city, room count, maximum **base rent**,
minimum floor area and maximum walking time to metro; long-term rental is required.
Use `walk_min,walk_max` for explicitly stated walking-time ranges, both equal for a
single value. `term` is `long_term` or `short_term`; source_kind is `individual`,
`category`, `manual` or `synthetic`. Enter monetary values in RUB. `fees` are monthly
mandatory fees, `deposit` and `commission` are monetary amounts, not percentages.
Leave an unknown field blank; zero means explicitly stated zero. Include an evidence
summary and optional source link. Do not copy a number from a nearby, unrelated listing.

Known violations are rejected, unknown criteria are sent for review, and category links
cannot establish an individual listing. Matches mean supplied conditions meet the hard
filters, not verified market availability. The preference score reports a range from
known values to a bounded optimistic value for missing fields: 30 for zero commission,
25 for monthly cost, 15 for move-in cost, 15 for area and 15 for walking time. Monthly
cost = base rent + mandatory fees; move-in = monthly cost + deposit + commission.
Unknown components do not become zero. Groups are sorted match/review/rejected, then
by known points; overlapping ranges do not establish which property is objectively best.
Only explicitly reviewed rows are exported.

**Validation (Dec 26, 2026):** 37 automated tests passed; the actual Streamlit route
was checked in a local Chromium browser. On 7 fixed public search-result summaries
supplied manually (one individual listing reference, six category references),
deterministic comparison yielded 1 match, 3 review and 3 rejected. The separate
local-Qwen text classifier abstained on all seven, illustrating why numeric constraints
are checked in code. The underlying site was not visited by the application, availability
and missing conditions were not verified, and these real-world records are not in the repo.
