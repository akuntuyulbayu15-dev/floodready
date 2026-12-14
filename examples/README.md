# Examples

## Library API

```bash
PYTHONPATH=src python3 examples/example.py
```

Prints a Siaga assessment and a checkbox-Markdown go-bag checklist for
a family of four with a pet and medical needs.

## CLI

```bash
# Alert assessment (text and JSON)
floodready assess --rain-mm 80 --river-cm 260 --bankfull-cm 300
floodready assess --rain-mm 80 --river-cm 200 --upstream-rain-mm 120 --json

# Go-bag checklist (text, Markdown checkboxes, JSON)
floodready gobag --adults 2 --children 1 --elderly 1 --pets 1 --medical
floodready gobag --adults 2 --children 1 --format markdown > gobag.md
floodready gobag --adults 1 --days 7 --json
```

Sample generated checklist: [`gobag-family.md`](gobag-family.md).
