# LeadForge Pro

Automated B2B lead prospecting CLI: keyword + city → multi-source lead list + contact enrichment + AI-personalized emails + multi-format exports, all in under 3 minutes.

## Features

- **3 discovery sources**: Google Places API, Pages Jaunes (scraping), Google organic search
- **Smart deduplication**: merge leads across sources, +15 score bonus for multi-source presence
- **Contact enrichment**: email extraction, decision maker identification, business intel
- **AI personalization**: Claude Haiku generates French B2B emails + subject lines
- **3 export formats**: Excel (3 sheets + color scoring), HubSpot/Lemlist CSV, human-readable TXT

## Installation

```bash
pip install -e .
```

## Configuration

```bash
cp .env.example .env
# Edit .env and add your API keys
```

Required API keys (in `.env`):
- `GOOGLE_PLACES_API_KEY` — Google Maps Platform (Places API enabled)
- `ANTHROPIC_API_KEY` — For AI email generation (optional, use `--no-ai` to skip)

## Usage

```bash
leadforge search --keyword "boulangerie artisanale" --city "Bordeaux" --count 40

# With options
leadforge search \
  --keyword "agence immobilière" \
  --city "Lyon" \
  --count 60 \
  --no-ai \
  --format excel,csv
```

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `--keyword` | required | Business type to search |
| `--city` | required | Target city |
| `--count` | 40 | Max leads to collect |
| `--service` | "" | Optional service qualifier appended to keyword |
| `--no-ai` | false | Skip AI email generation |
| `--format` | excel,csv,txt | Comma-separated export formats |

## Output

Files are saved to `./leadforge_output/` with naming:
```
{keyword-slug}_{city-slug}_{YYYYMMDD}.xlsx
{keyword-slug}_{city-slug}_{YYYYMMDD}.csv
{keyword-slug}_{city-slug}_{YYYYMMDD}.txt
```

### Excel Sheets
- **🏆 Top Leads**: Leads with score ≥ 60, red→yellow→green color scale on Score column
- **📋 All Leads**: All leads sorted by score descending
- **📊 Stats**: Campaign statistics, top categories, time saved estimate

### Lead Scoring (0-100)
| Criterion | Points |
|-----------|--------|
| Personal/role email found | +30 |
| Decision maker identified | +25 |
| Google rating ≥ 4.0 | +10 |
| ≥ 20 Google reviews | +10 |
| Website present | +10 |
| Found in 2+ sources | +15 |

## Graceful Degradation

- **No Google Places API key**: skips that source, continues with Pages Jaunes + Google Search
- **Pages Jaunes 403/429**: logs warning, returns partial results
- **No Anthropic API key**: skips AI generation (equivalent to `--no-ai`)
- **Network errors**: logged to `leadforge_errors.log`, never crash the pipeline

## Error Logging

Check `leadforge_errors.log` in the current directory for any non-fatal errors encountered during a campaign run.

## Requirements

- Python 3.9+
- See `requirements.txt` for dependencies
