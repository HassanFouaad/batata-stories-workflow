"""Offline checks for a single download and its next request. Run: python -B tools/test_fetch.py"""
import contextlib, io, sys, tempfile, unittest, urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch

URL = "https://github.com/example/program.bin"


def reply(body, status=200, span=None, length=None):
    response = io.BytesIO(body)
    response.url, response.status, response.headers = URL, status, {}
    if span is not None: response.headers["Content-Range"] = span
    if length is not None: response.headers["Content-Length"] = str(length)
    return response


def refused(span, url=URL):
    headers = {} if span is None else {"Content-Range": span}
    return urllib.error.HTTPError(url, 416, "Range Not Satisfiable", headers, io.BytesIO())


class Download(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.top = Path(tmp.name); self.to = self.top / "program.bin"; self.part = self.top / "program.bin.part"
        patch = mock.patch.object(fetch.urllib.request, "urlopen", side_effect=AssertionError("unexpected request"))
        self.open = patch.start(); self.addCleanup(patch.stop)

    def request(self, response, until=0, **options):
        self.open.reset_mock(); self.open.side_effect = [response]
        try:
            with contextlib.redirect_stdout(io.StringIO()): return fetch.download(URL, self.to, 10, until, **options)
        finally: self.open.assert_called_once()

    def test_416_needs_matching_size_and_checksum(self):
        for span, proof in ((None, True), ("bytes */*", True), ("bytes 0-2/3", True), ("bytes */2", True),
                            ("bytes */4", True), ("bytes */3", False), ("bytes */3", None)):
            with self.subTest(span=span, proof=proof):
                self.part.write_bytes(b"abc")
                known = fetch.digest(self.part) if proof else ("0" * 64 if proof is False else None)
                with self.assertRaisesRegex(ValueError, "416"): self.request(refused(span), known=known)
                self.assertFalse(self.to.exists()); self.assertFalse(self.part.exists())

    def test_416_can_finish_a_verified_download_through_get(self):
        hold = self.top / "Tools" / "_downloads" / "demo"; hold.mkdir(parents=True)
        part = hold / self.part.name; part.write_bytes(b"abc")
        row = {"from": URL, "url": URL, "program": self.to.name, "most_mb": 1, "sha256": {"any": fetch.digest(part)}}
        self.open.side_effect = [refused("bytes */3")]
        with mock.patch.object(fetch, "home", return_value=self.top), mock.patch.object(fetch, "programs", return_value={"demo": row}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fetch.get("demo"), 0)
        self.open.assert_called_once()
        self.assertEqual((self.top / "Tools" / "demo" / self.to.name).read_bytes(), b"abc")

    def test_416_from_an_untrusted_redirect_cannot_finish_the_download(self):
        self.part.write_bytes(b"abc")
        with self.assertRaises(ValueError): self.request(refused("bytes */3", "https://example.org/file"), known=fetch.digest(self.part))
        self.assertFalse(self.to.exists())

    def test_416_without_a_partial_is_an_error(self):
        with self.assertRaises(urllib.error.HTTPError) as caught: self.request(refused("bytes */0"))
        caught.exception.close(); self.assertFalse(self.to.exists())

    def test_range_can_cover_only_some_of_the_remaining_file(self):
        self.part.write_bytes(b"ab")
        self.assertFalse(self.request(reply(b"cd", 206, "bytes 2-3/6", 2)))
        self.assertEqual(self.open.call_args.args[0].get_header("Range"), "bytes=2-")
        self.assertFalse(self.to.exists()); self.assertEqual(self.part.read_bytes(), b"abcd")
        self.assertTrue(self.request(reply(b"ef", 206, "bytes 4-5/6")))
        self.assertEqual(self.open.call_args.args[0].get_header("Range"), "bytes=4-")
        self.assertEqual(self.to.read_bytes(), b"abcdef"); self.assertFalse(self.part.exists())

    def test_bad_ranges_never_append(self):
        self.part.write_bytes(b"ab")
        for span, length in ((None, 2), ("bytes */4", 2), ("bytes 2-3/*", 2), ("bytes 0-1/4", 2), ("bytes 3-4/5", 2),
                             ("bytes 2-1/4", None), ("bytes 2-4/4", 3), ("bytes 2-3/4", 3), ("bytes 2-3/12", 2)):
            with self.subTest(span=span, length=length):
                with self.assertRaises(ValueError): self.request(reply(b"cd", 206, span, length))
                self.assertFalse(self.to.exists()); self.assertEqual(self.part.read_bytes(), b"ab")

    def test_long_range_body_does_not_corrupt_the_prefix(self):
        self.part.write_bytes(b"ab")
        with self.assertRaises(ValueError): self.request(reply(b"cdef", 206, "bytes 2-3/6"))
        self.assertFalse(self.to.exists()); self.assertEqual(self.part.read_bytes(), b"ab")

    def test_deadline_at_the_declared_end_cannot_hide_excess_bytes(self):
        self.part.write_bytes(b"ab")
        response = reply(b"", 206, "bytes 2-3/4"); response.read = mock.Mock(side_effect=[b"cd", b"excess"])
        with mock.patch.object(fetch.time, "time", side_effect=[1, 3, 3]), self.assertRaises(ValueError):
            self.request(response, until=2)
        self.assertFalse(self.to.exists()); self.assertEqual(self.part.read_bytes(), b"ab")

    def test_server_can_ignore_range_and_restart(self):
        self.part.write_bytes(b"old")
        self.assertTrue(self.request(reply(b"fresh", length=5)))
        self.assertEqual(self.to.read_bytes(), b"fresh")

    def test_short_bodies_stay_partial_until_the_whole_file_arrives(self):
        self.assertFalse(self.request(reply(b"ab", length=6)))
        self.assertFalse(self.to.exists()); self.assertEqual(self.part.read_bytes(), b"ab")
        self.assertFalse(self.request(reply(b"cd", 206, "bytes 2-5/6")))
        self.assertFalse(self.to.exists()); self.assertEqual(self.part.read_bytes(), b"abcd")
        self.assertTrue(self.request(reply(b"ef", 206, "bytes 4-5/6", 2)))
        self.assertEqual(self.to.read_bytes(), b"abcdef")

    def test_bad_or_oversize_full_responses_never_finish(self):
        for response in (reply(b"ab", 206, "bytes 0-1/2"), reply(b"ab", 200, "bytes 0-1/2"), reply(b"ab", 204),
                         reply(b"ab", length=-1), reply(b"ab", length=11), reply(b"ab", length=1), reply(b"a" * 11), reply(b"")):
            with self.subTest(status=response.status, headers=response.headers):
                with self.assertRaises(ValueError): self.request(response)
                self.assertFalse(self.to.exists())

    def test_oversize_partial_or_cache_is_refused_before_any_request(self):
        self.part.write_bytes(b"x" * 11)
        with self.assertRaises(ValueError): fetch.download(URL, self.to, 10, 0)
        self.assertFalse(self.to.exists())
        self.to.write_bytes(b"x" * 11)
        with self.assertRaises(ValueError): fetch.download(URL, self.to, 10, 0)
        self.open.assert_not_called()

    def test_unknown_length_needs_eof_even_if_the_deadline_falls_after_the_last_chunk(self):
        with mock.patch.object(fetch.time, "time", side_effect=[1, 3, 3]):
            self.assertFalse(self.request(reply(b"abc"), until=2))
        self.assertFalse(self.to.exists()); self.assertEqual(self.part.read_bytes(), b"abc")
        self.assertTrue(self.request(reply(b"abcd")))
        self.assertEqual(self.to.read_bytes(), b"abcd")

    def test_read_timeout_is_not_eof(self):
        response = reply(b""); response.read = mock.Mock(side_effect=[b"abc", TimeoutError()])
        with self.assertRaises(TimeoutError): self.request(response)
        self.assertFalse(self.to.exists()); self.assertEqual(self.part.read_bytes(), b"abc")


if __name__ == "__main__": unittest.main()
