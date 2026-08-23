# Folder Structure

```
Fresh-Produce-Inventory-Shelf-Life-Analytics/
│
├── data/
│   ├── raw/                       Source CSVs. Immutable — never written to.
│   │   ├── providers_data.csv
│   │   ├── receivers_data.csv
│   │   ├── food_listings_data.csv
│   │   └── claims_data.csv
│   ├── interim/                   Cleaned and typed, not yet enriched
│   ├── processed/                 Analytics-ready with engineered features
│   ├── exports/                   Flat feeds for Excel and Power BI
│   └── freshiq.db                 SQLite star schema (gitignored, rebuildable)
│
├── src/freshiq/
│   ├── config/
│   │   ├── paths.py               Every path in the project, resolved here
│   │   └── settings.py            Every business assumption, A-01 to A-17
│   ├── utils/
│   │   ├── logging_utils.py       Idempotent console + file logging
│   │   ├── io_utils.py            Defensive read/write
│   │   └── date_utils.py          Explicit multi-format date parsing
│   ├── ingestion/
│   │   ├── loader.py              Typed container for the four raw tables
│   │   ├── profiler.py            Column and dataset profiling
│   │   ├── integrity.py           Referential integrity and drift checks
│   │   └── semantics.py           Fitness-for-purpose findings (SEM-01..09)
│   ├── cleaning/
│   │   ├── audit.py               Transformation log
│   │   ├── coercion.py            Type coercion (raises, never nulls)
│   │   ├── dates.py               Date parsing and calendar parts
│   │   ├── text.py                Whitespace, casing, newline flattening
│   │   ├── phone.py               Phone normalisation and validity
│   │   ├── redundancy.py          Runtime-verified column removal
│   │   ├── enrichment.py          Category, archetype and status enrichment
│   │   ├── geography.py           Derived Region/Zone/Dark Store (A-17)
│   │   ├── validation.py          Business-rule flagging and assertions
│   │   └── pipeline.py            Orchestrator
│   ├── features/
│   │   ├── allocation.py          The A-16 allocation rule
│   │   ├── inventory.py           Position, utilisation, turnover
│   │   ├── shelf_life.py          Expiry, freshness, waste risk
│   │   ├── demand.py              Rates, rolling windows, day-part
│   │   ├── classification.py      ABC, XYZ, planning strategy
│   │   ├── replenishment.py       Safety stock, reorder point
│   │   ├── financial.py           Estimated revenue, waste, lost revenue
│   │   ├── supplier.py            Supplier quality scoring
│   │   ├── health.py              Business Health Score
│   │   └── pipeline.py            Orchestrator
│   ├── database/
│   │   ├── builder.py             Schema build and validation
│   │   ├── loader.py              Dimensional load with surrogate keys
│   │   └── query_runner.py        Parses and executes the query library
│   ├── analytics/
│   │   ├── kpi.py                 KPI engine
│   │   ├── catalogue.py           71 KPI definitions
│   │   ├── summaries.py           Pre-aggregated tables
│   │   └── pipeline.py            Orchestrator
│   └── reporting/
│       ├── palette.py             Validated colour system
│       ├── figures.py             Chart generation
│       ├── excel_export.py        Workbook generation
│       ├── profile_report.py      Phase 1 report renderer
│       ├── cleaning_report.py     Phase 2 audit renderer
│       ├── query_catalogue.py     Phase 5 catalogue renderer
│       └── kpi_report.py          Phase 9 catalogue renderer
│
├── sql/
│   ├── ddl/schema.sql             Star schema, constraints, indexes
│   ├── views/analytical_views.sql Six analytical views
│   └── queries/                   57 business queries in seven themes
│
├── scripts/                       01–06, one per pipeline phase
├── powerbi/                       M, DAX, theme, 8-page specification
├── excel/docs/                    Power Query and Power Pivot build guide
├── docs/                          This documentation set
├── reports/                       Generated artefacts (profiling, SQL, figures, Excel)
├── tests/                         187 tests
├── logs/                          Timestamped run logs (gitignored)
│
├── Makefile                       Entry points — `make help`
├── pyproject.toml                 Packaging, pytest, ruff, black, mypy
├── requirements.txt               Runtime dependencies
└── README.md
```

## Conventions

**`data/raw/` is never written to.** Everything downstream can be deleted and
rebuilt with `make pipeline`.

**Scripts are numbered by phase.** `01` through `06` run in order; `make pipeline`
runs all of them.

**Reports are generated, never hand-written.** Anything in `reports/` is
produced by a script, so it cannot drift from the data it describes.

**One module, one concern.** A file named `phone.py` normalises phone numbers
and does nothing else. The orchestration lives in `pipeline.py` at each layer.

**Dependencies run downward only.** `config` → `utils` → `ingestion` → `cleaning`
→ `features` → `{database, analytics}` → `reporting`.
