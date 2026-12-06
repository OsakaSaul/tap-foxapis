# tap-foxapis

A [Singer](https://www.singer.io) tap for [FoxAPIs](https://foxapis.com/docs?ref=gh-singer-tap), built with the [Meltano Singer SDK](https://sdk.meltano.com). It reads three sourced record sets into your warehouse.

| Stream | What it holds | Incremental by |
| --- | --- | --- |
| `form_d_raises` | Private raises filed on Form D, with the amounts and the filing link | `filed` |
| `layoffs` | US layoff records with company, place, headcount and the notice link | `date` |
| `executive_changes` | Executive appointments and departures, one record per filing | `filed` |

Each record returned is charged in credits from the account of your key; what a call costs is listed at https://foxapis.com/pricing?ref=gh-singer-tap . A request that returns nothing is not charged. A key with free starting credits: https://foxapis.com/trial?ref=gh-singer-tap . Start with a recent `start_date` and a small `page_size`.

## Install

```bash
pipx install tap-foxapis
```

With Meltano, from your project:

```bash
meltano add extractor tap-foxapis
meltano config tap-foxapis set api_key <your key>
meltano run tap-foxapis target-jsonl
```

## Settings

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `api_key` | yes | | Your FoxAPIs key. Kept secret. |
| `start_date` | no | | Earliest filing or notice date on the first run (YYYY-MM-DD). Later runs continue from the saved state. |
| `page_size` | no | 100 | Records per request (executive changes: filings per request). |
| `state` | no | | Two-letter US state code (Form D raises and layoffs). |
| `industry` | no | | Industry group text (Form D raises). |
| `company` | no | | Company name words (layoffs and executive changes). |
| `min_employees` | no | | Smallest headcount (layoffs). |
| `cik` | no | | Company registry number (executive changes). |
| `base_url` | no | `https://api.foxapis.com` | Leave the default. |

Run `tap-foxapis --about` for the same list from the tool.

## Develop

```bash
pip install -e ".[dev]"
pytest
```

The tests replace the HTTP answers and need no key. The REST reference is https://foxapis.com/openapi.json .

## Not for

Do not use these records to decide on credit, employment, housing or insurance eligibility.

## License

MIT

---

Part of the Fox family, made by one developer: [FoxAPIs](https://foxapis.com), [FoxPlug](https://foxplug.com), [GetFoxChat](https://getfoxchat.com) and [MentionFox](https://mentionfox.com). Every product is listed at https://github.com/OsakaSaul/OsakaSaul .
