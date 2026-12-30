# Evidence-linked reconciliation demo

A user-directed, AI-assisted Python prototype for comparing two structured CSV exports. Identifies missing records, duplicates and field discrepancies, with exact source-line references.

## Try it
Python 3.11; standard library only.

    python -B -m unittest -v
    python -B reconcile.py sample/orders.csv sample/invoices.csv output-new
    python -B verify_package.py output-new --pin DIGEST

Replace DIGEST with the manifest_sha256 printed by reconcile.py; retain it independently. Output directory must not already exist.

## Scope
14 authored tests. Synthetic data only. Fixed CSV schema; no PDF/OCR or multiline CSV. Verification checks file bytes and input-row coverage, not source truth or business correctness. No production security or independently measured superiority claim.

MIT licensed; see `LICENSE`. No private research archives or customer records included.

Part of the research and verification portfolio at https://tbecodin.github.io/
