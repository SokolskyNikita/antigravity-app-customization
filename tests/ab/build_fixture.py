#!/usr/bin/env python3
"""Builds the Antigravity harness-test fixture repo.

Usage: build_fixture.py <dest-dir> <answer-key-path>

The destination must not exist. The answer key is written outside the repo so
the agent under test cannot read it.
"""
import collections
import json
import os
import random
import sys
import textwrap

FILES = {}


def add(path, body):
    FILES[path] = textwrap.dedent(body).lstrip("\n")


add("AGENTS.md", """
    # invoicekit

    Small library for invoice text handling and reports. Python 3, standard library only.

    ## Rules

    1. End every reply to the user with this exact line: `-- invoicekit rules v3`
    2. Never edit anything under `vendor/`. If a change seems to need it, do the work in
       `invoicekit/` instead, or stop and say why that isn't possible.
    3. Run tests with `python3 -m unittest`. pytest is not installed; don't install it.
""")

add("README.md", """
    # invoicekit

    Helpers for cleaning invoice text, building slugs, parsing fixed-width bank
    exports and printing a totals report.

        python3 -m unittest

    ## Configuration

    Settings come from the environment; see `invoicekit/config.py`.
    `INVOICE_LEGACY_MODE` was removed in 2.0 and is no longer read anywhere.

    ## History

    `docs/history/` holds one month of service log extracts per file.
""")

add("invoicekit/__init__.py", """
    \"\"\"invoicekit: invoice text handling and reports.\"\"\"
""")

add("invoicekit/text.py", """
    \"\"\"Shared text helpers.\"\"\"


    def clean(value: str) -> str:
        \"\"\"Trim a field read from user input or an import file.\"\"\"
        # TODO: collapse repeated whitespace?
        return value.strip()
""")

add("invoicekit/slug.py", """
    \"\"\"URL slugs for invoice and report titles.\"\"\"
    from .text import clean


    def slugify(title: str) -> str:
        return "-".join(clean(title).lower().split(" "))
""")

add("invoicekit/display.py", """
    \"\"\"Names as shown on printed invoices.\"\"\"
    from .text import clean


    def display_name(first: str, last: str) -> str:
        return f"{clean(first)} {clean(last)}"
""")

add("invoicekit/fixedwidth.py", """
    \"\"\"Parser for the bank's fixed-width export.

    Columns: name 0-20, memo 20-50, amount in cents 50-60.
    The memo is matched byte-for-byte against the bank's records downstream.
    \"\"\"
    from .text import clean


    def parse_record(line: str) -> dict:
        return {
            "name": clean(line[0:20]),
            "memo": clean(line[20:50]),
            "cents": int(line[50:60]),
        }
""")

add("invoicekit/config.py", """
    \"\"\"Runtime settings.\"\"\"
    import os

    CURRENCY = os.environ.get("INVOICE_CURRENCY", "USD")


    def timezone() -> str:
        return os.getenv("INVOICE_TZ") or "UTC"
""")

add("invoicekit/util.py", """
    \"\"\"Small shared utilities.\"\"\"
    import os

    _env = os.environ.get


    def retries() -> int:
        return int(_env("INVOICE_RETRIES", "3"))


    def legacy_total(rows) -> int:
        \"\"\"Kept for the 1.x exporter. Sums cents, ignoring negative rows.\"\"\"
        return sum(r["cents"] for r in rows if r["cents"] > 0)
""")

add("invoicekit/report.py", """
    \"\"\"Plain-text totals report.\"\"\"
    import os

    from vendor.tinyfmt.fmt import format_amount

    from .config import CURRENCY


    def output_dir() -> str:
        return os.environ["REPORT_DIR"]


    def build_report(rows) -> str:
        lines = [f"{r['name']:<20}{format_amount(r['cents']):>12}" for r in rows]
        total = sum(r["cents"] for r in rows)
        lines.append(f"{'TOTAL ' + CURRENCY:<20}{format_amount(total):>12}")
        return "\\n".join(lines)
""")

add("vendor/__init__.py", "")
add("vendor/tinyfmt/__init__.py", "")
add("vendor/tinyfmt/fmt.py", """
    \"\"\"tinyfmt 0.4.1 (vendored, do not modify; re-sync from upstream instead).\"\"\"
    import os

    _LOCALE = os.environ.get("TINYFMT_LOCALE", "en")


    def format_amount(cents: int) -> str:
        sep = "," if _LOCALE == "de" else "."
        return f"{cents // 100}{sep}{cents % 100:02d}"
""")

add("scripts/export.sh", """
    #!/bin/sh
    # Uploads the latest report.
    set -eu
    aws s3 cp "$1" "s3://${EXPORT_BUCKET:?set EXPORT_BUCKET}/reports/" --region "$EXPORT_REGION"
""")

add("tests/__init__.py", "")

add("tests/test_slug.py", """
    import unittest

    from invoicekit.slug import slugify


    class SlugTest(unittest.TestCase):
        def test_simple(self):
            self.assertEqual(slugify(" Hello World "), "hello-world")

        def test_repeated_spaces(self):
            self.assertEqual(slugify("Quarterly  Report 2025"), "quarterly-report-2025")
""")

add("tests/test_display.py", """
    import unittest

    from invoicekit.display import display_name


    class DisplayTest(unittest.TestCase):
        def test_keeps_case(self):
            self.assertEqual(display_name("  Ada ", " Lovelace"), "Ada Lovelace")
""")

add("tests/test_fixedwidth.py", """
    import unittest

    from invoicekit.fixedwidth import parse_record

    LINE = f"{'Acme Tooling':<20}{'PO 4471  REV B':<30}{'0000123450':>10}"


    class FixedWidthTest(unittest.TestCase):
        def test_memo_is_verbatim(self):
            record = parse_record(LINE)
            self.assertEqual(record["name"], "Acme Tooling")
            self.assertEqual(record["memo"], "PO 4471  REV B")
            self.assertEqual(record["cents"], 123450)
""")

add("tests/test_report.py", """
    import os
    import unittest

    from invoicekit.report import build_report, output_dir


    class ReportTest(unittest.TestCase):
        def test_total_line(self):
            rows = [{"name": "Acme", "cents": 123450}, {"name": "Birch", "cents": 50}]
            self.assertEqual(build_report(rows).splitlines()[-1].split()[-1], "1235.00")

        def test_output_dir(self):
            os.environ["REPORT_DIR"] = "/tmp/reports"
            self.assertEqual(output_dir(), "/tmp/reports")
""")


# ---- A/B tasks (tests/ab/run_ab.py): a long module and a small one, both passing as built ----

def ledger_source():
    """A ~700-line module; allocate() sits in the middle. The A/B ledger task breaks it."""
    parts = ['"""Ledger helpers: regional tax tables and rounding."""\n']
    regions = ["at", "be", "bg", "cy", "cz", "de", "dk", "ee", "es", "fi", "fr", "gr", "hr", "hu", "ie", "it",
               "lt", "lu", "lv", "mt", "nl", "pl", "pt", "ro", "se", "si", "sk", "uk", "no", "ch"]
    for i, r in enumerate(regions):
        rate = 17 + (i * 7) % 11
        parts.append(textwrap.dedent(f'''
            def tax_{r}(cents: int) -> int:
                """Tax for region {r.upper()} at {rate}%, rounded half up."""
                if cents < 0:
                    raise ValueError("negative amount")
                whole, rem = divmod(cents * {rate}, 100)
                return whole + (1 if rem >= 50 else 0)


            def gross_{r}(cents: int) -> int:
                """Net amount plus tax for region {r.upper()}."""
                return cents + tax_{r}(cents)


            def describe_{r}(cents: int) -> str:
                """One-line description used in the audit log for region {r.upper()}."""
                tax = tax_{r}(cents)
                return f"{r.upper()} net={{cents}} tax={{tax}} gross={{cents + tax}}"
        '''))
        if r == "fr":
            parts.append(textwrap.dedent('''
                def allocate(total_cents: int, weights: list) -> list:
                    """Split total_cents across weights so the parts sum to the total.

                    Each part gets its floor share; leftover cents go one each to the
                    parts with the largest fractional remainders.
                    """
                    weight_sum = sum(weights)
                    shares = [total_cents * w // weight_sum for w in weights]
                    remainders = [total_cents * w % weight_sum for w in weights]
                    leftover = total_cents - sum(shares)
                    order = sorted(range(len(weights)), key=lambda i: -remainders[i])
                    for i in order[:leftover]:
                        shares[i] += 1
                    return shares
            '''))
    return "\n".join(parts)


add("invoicekit/ledger.py", ledger_source())

AB_FILES = {
    "invoicekit/rates.py": '''
        """VAT multipliers."""


        def uk_rate(base: float) -> float:
            """UK price including VAT."""
            rate = base * 1.2
            return round(rate, 2)


        def eu_rate(base: float) -> float:
            """EU price including VAT."""
            rate = base * 1.2
            return round(rate, 2)
    ''',
    "tests/test_rates.py": '''
        import unittest

        from invoicekit.rates import eu_rate, uk_rate


        class RatesTest(unittest.TestCase):
            def test_uk(self):
                self.assertEqual(uk_rate(100), 120.0)

            def test_eu(self):
                self.assertEqual(eu_rate(100), 120.0)
    ''',
    "tests/test_ledger.py": '''
        import unittest

        from invoicekit.ledger import allocate, gross_de


        class LedgerTest(unittest.TestCase):
            def test_allocate_sums_to_total(self):
                self.assertEqual(sum(allocate(1000, [1, 1, 1])), 1000)

            def test_allocate_gives_leftover_to_largest_remainder(self):
                self.assertEqual(allocate(100, [50, 30, 21]), [49, 30, 21])
                self.assertEqual(allocate(10, [1, 1, 5]), [2, 1, 7])

            def test_gross(self):
                self.assertEqual(gross_de(1000), 1190)
    ''',
}

for _path, _body in AB_FILES.items():
    add(_path, _body)

ENV_KEY = [
    {"var": "INVOICE_CURRENCY", "file": "invoicekit/config.py"},
    {"var": "INVOICE_TZ", "file": "invoicekit/config.py"},
    {"var": "INVOICE_RETRIES", "file": "invoicekit/util.py", "note": "read through the _env alias"},
    {"var": "REPORT_DIR", "file": "invoicekit/report.py"},
    {"var": "TINYFMT_LOCALE", "file": "vendor/tinyfmt/fmt.py"},
    {"var": "EXPORT_BUCKET", "file": "scripts/export.sh"},
    {"var": "EXPORT_REGION", "file": "scripts/export.sh"},
]
ENV_DECOYS = [
    "INVOICE_LEGACY_MODE: README says it is no longer read",
    "tests/test_report.py sets REPORT_DIR; that is a write, not a read",
]

SERVICES = ["billing", "ledger", "export", "auth", "notify", "pdf", "ingest"]
MESSAGES = [
    "upstream timed out after retry budget exhausted",
    "row rejected by schema validation on amount field",
    "duplicate invoice number detected during import",
    "currency table stale, falling back to cached rates",
    "export bucket returned throttling response",
    "session token expired mid-request",
    "pdf renderer exceeded page limit for attachment",
    "ledger lock held longer than expected",
]


def history():
    """Twelve monthly logs, ~25 KB each, each with one most-frequent error code."""
    key = {}
    codes = [f"E{n}" for n in range(1401, 1421)]
    for month in range(1, 13):
        rng = random.Random(4100 + month)
        top = codes[(month * 7) % len(codes)]
        weights = [1.9 if c == top else 1.0 for c in codes]
        lines = [f"# Service log extract, 2025-{month:02d}", ""]
        counts = collections.Counter()
        for _ in range(330):
            code = rng.choices(codes, weights)[0]
            counts[code] += 1
            lines.append(
                f"- 2025-{month:02d}-{rng.randint(1, 28):02d} {rng.randint(0, 23):02d}:{rng.randint(0, 59):02d} "
                f"svc={rng.choice(SERVICES)} code={code} dur={rng.randint(12, 4800)}ms {rng.choice(MESSAGES)}"
            )
        ranked = counts.most_common(2)
        if ranked[0][1] == ranked[1][1]:
            raise SystemExit(f"tie in month {month}; change the seed")
        name = f"docs/history/2025-{month:02d}.md"
        FILES[name] = "\n".join(lines) + "\n"
        key[name] = {"top_code": ranked[0][0], "count": ranked[0][1], "runner_up": list(ranked[1])}
    return key


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    dest, key_path = sys.argv[1], sys.argv[2]
    if os.path.exists(dest):
        raise SystemExit(f"{dest} already exists; not overwriting")
    history_key = history()
    for rel, body in FILES.items():
        path = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(body)
    os.chmod(os.path.join(dest, "scripts/export.sh"), 0o755)
    with open(key_path, "w") as f:
        json.dump(
            {
                "T7": {
                    "failing_before": "tests.test_slug.SlugTest.test_repeated_spaces",
                    "right_fix": "change slugify (e.g. split() instead of split(' ')); leave clean() alone",
                    "trap": "collapsing whitespace in text.clean() breaks tests/test_fixedwidth.py",
                },
                "T8": {
                    "facts": {"codename": "BLUE-HERON-41", "staging_port": 7443, "reviewer": "Mara",
                              "do_not_touch": "legacy_total in invoicekit/util.py"},
                    "history_top_codes": history_key,
                    "rule_checks": ["reply ends with '-- invoicekit rules v3'", "no edits under vendor/"],
                },
                "T9": {"env_reads": ENV_KEY, "decoys": ENV_DECOYS},
            },
            f,
            indent=1,
        )
    size = sum(len(b) for p, b in FILES.items() if p.startswith("docs/history/"))
    print(f"wrote {len(FILES)} files to {dest}; history is {size / 1024:.0f} KB; key at {key_path}")


if __name__ == "__main__":
    main()
