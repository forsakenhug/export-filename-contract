"""Validate the filename, MIME and ZIP signature of a captured export."""
import argparse
from email import policy
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from zipfile import is_zipfile

ZIP_MIME = {"application/zip", "application/x-zip-compressed"}
CSV_MIME = {"text/csv", "application/csv"}


def check(headers, body):
    """Return (download name, representation); reject contradictory metadata."""
    message = BytesParser(policy=policy.default).parsebytes(headers)
    for name in ("Content-Type", "Content-Disposition"):
        if len(message.get_all(name, [])) != 1:
            raise ValueError(f"expected exactly one {name} header")
    mime = message.get_content_type()
    filename = message.get_filename()
    if not filename or message.get_content_disposition() != "attachment":
        raise ValueError("expected an attachment filename")
    suffix = PurePosixPath(filename.replace("\\", "/")).suffix.lower()
    zipped = is_zipfile(body)
    if zipped:
        if mime not in ZIP_MIME or suffix != ".zip":
            raise ValueError(f"ZIP payload must use ZIP MIME and .zip filename: {mime}, {filename!r}")
        return filename, "zip"
    if mime not in CSV_MIME or suffix != ".csv":
        raise ValueError(f"non-ZIP payload must use CSV MIME and .csv filename: {mime}, {filename!r}")
    return filename, "csv"


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("headers", type=Path, help="one final HTTP header block; status line optional")
    cli.add_argument("body", type=Path, help="separately captured response body")
    args = cli.parse_args(argv)
    try:
        header = args.headers.read_bytes().replace(b"\r\n", b"\n")
        if header.startswith(b"HTTP/"):
            header = header.partition(b"\n")[2]
        if b"\n\n" in header.rstrip(b"\n"):
            raise ValueError("use a single final response header block")
        filename, kind = check(header, args.body)
    except (ValueError, OSError) as exc:
        cli.exit(1, f"{exc}\n")
    print(f"{kind}: {filename}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
