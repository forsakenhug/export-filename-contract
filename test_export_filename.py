import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from export_filename import check


def archive():
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        z.writestr("requirements.csv", "id,text\n1,demo\n")
        z.writestr("comments.csv", "id,note\n1,hello\n")
    buf.seek(0)
    return buf


def headers(mime, parameter):
    return f"Content-Type: {mime}\r\nContent-Disposition: attachment; {parameter}\r\n\r\n".encode()


class ContractTest(unittest.TestCase):
    def test_two_csv_archive_mislabeled(self):
        with self.assertRaisesRegex(ValueError, "must use ZIP MIME and .zip"):
            check(headers("application/zip", 'filename="Demo component.csv"'), archive())

    def test_two_csv_archive_fixed(self):
        self.assertEqual(check(headers("application/zip", 'filename="Demo component.zip"'), archive()), ("Demo component.zip", "zip"))

    def test_standalone_csv(self):
        self.assertEqual(check(headers("text/csv; charset=utf-8", 'filename="demo.csv"'), io.BytesIO(b"id\r\n1\r\n")), ("demo.csv", "csv"))

    def test_zip_body_mislabeled_as_csv_in_both_headers(self):
        with self.assertRaisesRegex(ValueError, "ZIP payload"):
            check(headers("text/csv", "filename=demo.csv"), archive())

    def test_header_filename_with_utf8(self):
        meta = headers("application/zip", "filename*=UTF-8''Revis%C3%A3o.zip")
        self.assertEqual(check(meta, archive())[1], "zip")

    def test_fake_zip(self):
        with self.assertRaisesRegex(ValueError, "non-ZIP"):
            check(headers("application/zip", "filename=demo.zip"), io.BytesIO(b"not a zip"))

    def test_missing_filename(self):
        with self.assertRaisesRegex(ValueError, "attachment filename"):
            check(headers("application/zip", "size=20"), archive())

    def test_cli_exit_status_and_real_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            where = Path(tmp)
            body = where / "response.body"
            body.write_bytes(archive().getvalue())
            meta = where / "headers.txt"
            cli = Path(__file__).with_name("export_filename.py")
            for extension, expected in (("csv", 1), ("zip", 0)):
                meta.write_bytes(b"HTTP/1.1 200 OK\r\n" + headers("application/zip", f"filename=demo.{extension}"))
                r = subprocess.run([sys.executable, str(cli), str(meta), str(body)], capture_output=True, text=True, check=False)
                self.assertEqual(r.returncode, expected, (r.stdout, r.stderr))
