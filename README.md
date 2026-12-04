# ce-credit-tracker

A local-first Python CLI for nurses and healthcare workers to track continuing-education (CE) credits, license renewal deadlines, and certificate PDFs. No accounts, no API keys, no cloud. Everything is stored in a single JSON file you own.

Built by Dylan Asdale, registered nurse and founder of **Asdale Dynamics, LLC** (Indiana, formed October 2026). Part of the LLC's practical tools line for healthcare workers, small business, and author tools. Education only — never medical advice.

## Usage

Copy and paste these commands to run the tracker:

### 1. Make the CLI runnable and initialize a data file

```bash
chmod +x ce_credit_tracker.py
./ce_credit_tracker.py init --file ce_credits.json
```

### 2. Register your professional license

```bash
./ce_credit_tracker.py add-license rn-in \
  --holder "Dylan Asdale" \
  --number "RN1234567" \
  --renewal-deadline "2027-09-30" \
  --required-hours 30 \
  --file ce_credits.json
```

### 3. Add continuing-education credits

```bash
./ce_credit_tracker.py add-credit rn-in \
  --title "Pain Management CE" \
  --hours 2 \
  --category pain_management \
  --earned-date "2026-01-15" \
  --expiry-date "2028-01-15" \
  --pdf "./certs/pain-management.pdf" \
  --file ce_credits.json

./ce_credit_tracker.py add-credit rn-in \
  --title "Implicit Bias in Healthcare" \
  --hours 1 \
  --category implicit_bias \
  --earned-date "2026-03-02" \
  --expiry-date "2028-03-02" \
  --file ce_credits.json
```

### 4. See your credits

```bash
./ce_credit_tracker.py list-credits rn-in --file ce_credits.json
```

### 5. Check progress toward renewal

```bash
./ce_credit_tracker.py summary rn-in --file ce_credits.json
```

### 6. See what expires soon (next 90 days by default)

```bash
./ce_credit_tracker.py expiring --days 90 --file ce_credits.json
```

### Other commands

Remove a credit by id:

```bash
./ce_credit_tracker.py remove-credit <credit-id> --file ce_credits.json
```

Run with `python3` instead of directly:

```bash
python3 ce_credit_tracker.py summary rn-in --file ce_credits.json
```

Use a different data file location via `--file` or the `CE_TRACKER_DATA_FILE` environment variable.

## How it works

- Data lives in one local JSON file (`ce_credits.json` by default) in your current folder.
- Each license records holder, license number, renewal deadline, required hours, and optional per-category hour requirements.
- Each credit records title, hours, category, earned date, expiry date, and an optional local path to the certificate PDF.
- The `summary` command totals hours by category, compares against requirements, flags expired credits, and shows days until renewal with overdue/due-soon status.
- The `expiring` command lists licenses and credits expiring within a window you choose.
- No network calls, no secrets, no personal data stored by the tool itself — your data stays on your machine.

## Running the tests

```bash
python3 -m pytest
```

## License

MIT. Copyright (c) 2026 Asdale Dynamics, LLC. Credit to Asdale Dynamics, LLC.
