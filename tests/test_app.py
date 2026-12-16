"""End to end through the local web app: upload, gate 1, report details, gate 2 (app.py)."""
import os
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
import uuid

import support  # noqa: F401
from support import ROOT

try:
    import openpyxl  # noqa: F401
    HAVE_XLSX = True
except ImportError:
    HAVE_XLSX = False

SAMPLES = os.path.join(ROOT, "templates", "samples")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


@unittest.skipUnless(HAVE_XLSX, "openpyxl not installed")
class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import app
        cls.app = app
        cls.runs = tempfile.mkdtemp()
        cls._old_runs, app.RUNS = app.RUNS, cls.runs
        cls.server = app.make_server(0)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.opener = urllib.request.build_opener(_NoRedirect)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.app.RUNS = cls._old_runs
        shutil.rmtree(cls.runs, ignore_errors=True)

    def post(self, path, data, ctype="application/x-www-form-urlencoded"):
        if isinstance(data, dict):
            data = urllib.parse.urlencode(data).encode()
        req = urllib.request.Request(self.base + path, data=data, headers={"Content-Type": ctype}, method="POST")
        try:
            r = self.opener.open(req)
            return r.status, r.headers.get("Location"), r.read().decode()
        except urllib.error.HTTPError as err:
            return err.code, err.headers.get("Location"), err.read().decode()

    def location(self, path):
        """Where a GET redirects to (without following it)."""
        try:
            return self.opener.open(self.base + path).headers.get("Location")
        except urllib.error.HTTPError as err:
            return err.headers.get("Location")

    def get(self, path):
        return urllib.request.urlopen(self.base + path).read().decode()

    def upload(self, files):
        boundary = uuid.uuid4().hex
        body = b""
        for slot, name in files.items():
            with open(os.path.join(SAMPLES, name), "rb") as f:
                data = f.read()
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{slot}\"; filename=\"{name}\"\r\n"
                     f"Content-Type: application/octet-stream\r\n\r\n").encode() + data + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        return self.post("/run", body, f"multipart/form-data; boundary={boundary}")

    FILES = {"a_xlsx": "sample_company_a.xlsx", "a_prices": "sample_prices_a.csv",
             "b_xlsx": "sample_company_b.xlsx", "b_prices": "sample_prices_b.csv", "peers": "peers.csv"}

    def test_full_flow_from_upload_to_sign_off(self):
        status, loc, _ = self.upload(self.FILES)
        self.assertEqual(status, 303)
        run = loc
        # A new run opens on the checks screen
        self.assertEqual(self.location(run), run + "/checks")
        page = self.get(run + "/checks")
        self.assertIn("Checks and values", page)
        self.assertIn("All consistency checks passed", page)
        self.assertIn("FinValue assistant", page)
        page = self.get(run + "/weights")
        self.assertIn("Gate 1", page)
        self.assertIn("1000 : 1463", page)
        self.assertIn("AI confidence", page)
        self.assertIn("Suggested", page)
        # Ratio and sign-off wait for gate 1
        self.assertEqual(self.location(run + "/ratio"), run + "/weights")
        self.assertIn("Draft report", self.get(run + "/report"))

        # Gate 2 is refused before gate 1
        status, _, body = self.post(run + "/signoff", {"by": "R", "reg_no": "X", "final_n": 2, "final_d": 3,
                                                       "confirm": "yes"})
        self.assertEqual(status, 400)
        self.assertIn("Approve the weights", body)

        # Weights must add to 100%
        good = {"by": "R. Valuer"}
        for slot in "ab":
            good.update({f"w_{slot}_market": 30, f"w_{slot}_ccm": 30, f"w_{slot}_dcf": 20,
                         f"w_{slot}_ecv": 20, f"w_{slot}_nav": 0})
        status, _, body = self.post(run + "/approve", good)
        self.assertEqual(status, 400)
        self.assertIn("Tick the box to approve", body)
        good["confirm"] = "yes"
        bad = dict(good, w_b_nav=10)
        status, _, body = self.post(run + "/approve", bad)
        self.assertEqual(status, 400)
        self.assertIn("Beta Fabrics Ltd: weights add up to 110%", body)
        self.assertIn("value='10'", body)  # the valuer's entry is kept on the error page
        status, loc, _ = self.post(run + "/approve", good)
        self.assertEqual((status, loc), (303, run + "/ratio"))
        page = self.get(run + "/ratio")
        self.assertIn("Range across weight scenarios", page)
        self.assertIn("AI fairness review", page)
        self.assertIn("· confidence", page)
        self.assertIn("Before you sign", self.get(run + "/signoff"))

        # Sign-off refused while the report has gaps
        signoff = {"by": "R. Valuer", "reg_no": "IBBI/RV/00/0000/00000", "final_n": 2, "final_d": 3,
                   "confirm": "yes"}
        status, _, body = self.post(run + "/signoff", signoff)
        self.assertEqual(status, 400)
        self.assertIn("TO COMPLETE", body)

        details = {"appointing_authority": "Boards", "appointment_date": "2026-11-20", "other_experts": "None",
                   "interest_disclosure": "No interest", "inspections": "Management discussions",
                   "a_description": "Spins yarn.", "b_description": "Finishes fabric."}
        self.assertEqual(self.post(run + "/details", details)[0], 303)
        self.assertEqual(self.post(run + "/signoff", signoff)[:2], (303, run + "/report"))
        self.assertIn("Signed off · locked", self.get(run + "/report"))

        report = self.get(run + "/report.md")
        self.assertIn("**Signed off by R. Valuer (IBBI/RV/00/0000/00000)", report)
        self.assertNotIn("[TO COMPLETE]", report)
        self.assertEqual(report.count("| Covered |"), 12)
        self.assertIn("## Annexure 6: AI fairness review", report)

        # Locked after sign-off
        self.assertEqual(self.post(run + "/approve", good)[0], 409)

    def test_missing_price_file_and_vwap_is_explained(self):
        files = dict(self.FILES)
        del files["b_prices"]
        status, _, body = self.upload(files)
        self.assertEqual(status, 400)
        self.assertIn("no share price file uploaded and no VWAP", body)

    def test_unknown_run_and_path_tricks_are_404(self):
        for path in ("/run/000000000000", "/files/../app.py", "/run/../state.json"):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self.get(path)
            self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
