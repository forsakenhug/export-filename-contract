# Export Filename Contract

A small offline CI check for endpoints that can return either a standalone CSV or a ZIP with multiple reports. A ZIP served as report.csv fails even when the Content-Type is correct; a real CSV control still passes.

Capture the final HTTP response headers and body into separate local files, then run:

    python export_filename.py headers.txt response.body

Success prints the declared filename and detected branch and returns 0. A mismatch or missing header returns 1. It reads the ZIP signature without extracting files, performs no network calls, and never renames the submitted files. The CSV branch checks the metadata and that the body is not a ZIP; it does not validate rows, encoding, or a business schema. Keep authorization and any customer data out of fixtures.

Tests:

    python -B -m unittest -v
    python -B http_smoke.py

The loopback smoke test captures three responses: the same two-CSV ZIP served as .csv and as .zip, plus a plain CSV. This exercises the mismatch described in [Vulcan #814](https://github.com/mitre/vulcan/issues/814) using synthetic responses; it does not run Vulcan or patch its export controllers.
