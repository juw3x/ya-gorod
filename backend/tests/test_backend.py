import importlib.util
import os
import sys
import unittest
from datetime import datetime, timezone

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ.setdefault("ADMIN_USERNAME", "tester")
os.environ.setdefault("ADMIN_PASSWORD", "super-secret-password")
os.environ.setdefault("ADMIN_SECRET", "test-secret-key-0123456789abcdef")

import config  # noqa: E402
import validators  # noqa: E402

HAS_FASTAPI = importlib.util.find_spec("fastapi") is not None
HAS_PARSER_DEPS = (
    importlib.util.find_spec("httpx") is not None
    and importlib.util.find_spec("bs4") is not None
    and importlib.util.find_spec("sqlalchemy") is not None
)


class ConfigTests(unittest.TestCase):
    def test_safe_http_url(self):
        self.assertTrue(config.is_safe_http_url("https://example.com/path?a=1"))
        self.assertTrue(config.is_safe_http_url("http://localhost:8000"))
        self.assertFalse(config.is_safe_http_url("javascript:alert(1)"))
        self.assertFalse(config.is_safe_http_url("ftp://example.com/file"))
        self.assertFalse(config.is_safe_http_url("https://"))
        self.assertFalse(config.is_safe_http_url("/media/abc.png"))

    def test_safe_media_url(self):
        self.assertTrue(config.is_safe_media_url("https://cdn-telegram.org/a.jpg"))
        self.assertTrue(config.is_safe_media_url("/media/abc123.png"))
        self.assertFalse(config.is_safe_media_url("/media/../etc/passwd"))
        self.assertFalse(config.is_safe_media_url("javascript:alert(1)"))
        self.assertFalse(config.is_safe_media_url("//evil.example/x.png"))

    def test_allowed_proxy_url(self):
        self.assertTrue(config.is_allowed_proxy_url("https://cdn4.telesco.pe/file/123"))
        self.assertTrue(config.is_allowed_proxy_url("https://rus-noyabrsk.ru/img.jpg"))
        self.assertFalse(config.is_allowed_proxy_url("https://evil.example/img.jpg"))
        self.assertFalse(config.is_allowed_proxy_url("https://telesco.pe.evil.example/img.jpg"))
        self.assertFalse(config.is_allowed_proxy_url("file:///etc/passwd"))

    def test_utcnow_is_naive_utc(self):
        now = config.utcnow()
        self.assertIsNone(now.tzinfo)
        delta = abs((datetime.now(timezone.utc).replace(tzinfo=None) - now).total_seconds())
        self.assertLess(delta, 5)


class ValidatorTests(unittest.TestCase):
    def _valid_payload(self):
        return {
            "title": "Концерт",
            "organizer": "ДК Русь",
            "description": "Описание",
            "address": "ул. Советская, 79",
            "contact_name": "Иван Иванов",
            "phone": "+79001234567",
            "category": "Концерт",
            "age_rating": "12+",
            "is_free": False,
            "price": 500,
            "schedule_type": "single",
            "sessions": [{"date": "2026-12-25", "startTime": "18:00", "endTime": "20:00"}],
        }

    def test_valid_proposal(self):
        self.assertEqual(validators.validate_proposal_payload(self._valid_payload()), {})

    def test_rejects_string_false_as_true_and_bool_price(self):
        p = self._valid_payload()
        p["is_free"] = "false"
        p["price"] = True
        errors = validators.validate_proposal_payload(p)
        self.assertIn("price", errors)

    def test_rejects_javascript_urls(self):
        p = self._valid_payload()
        p["ticket_url"] = "javascript:alert(1)"
        p["venue_url"] = "ftp://example.com"
        errors = validators.validate_proposal_payload(p)
        self.assertIn("ticket_url", errors)
        self.assertIn("venue_url", errors)

    def test_rejects_end_before_start(self):
        p = self._valid_payload()
        p["sessions"] = [{"date": "2026-12-25", "startTime": "20:00", "endTime": "18:00"}]
        errors = validators.validate_proposal_payload(p)
        self.assertIn("sessions.0.endTime", errors)


@unittest.skipUnless(HAS_FASTAPI, "fastapi is not installed")
class AuthTests(unittest.TestCase):
    def test_credentials_and_session(self):
        import auth

        self.assertTrue(auth.verify_credentials("tester", "super-secret-password"))
        self.assertFalse(auth.verify_credentials("tester", "wrong"))
        self.assertFalse(auth.verify_credentials("other", "super-secret-password"))
        token = auth.sign_session("tester")
        self.assertTrue(auth.verify_session(token))
        self.assertFalse(auth.verify_session(token + "x"))


@unittest.skipUnless(HAS_PARSER_DEPS, "parser dependencies are not installed")
class ParserHelperTests(unittest.TestCase):
    def test_extract_min_price_avoids_years_and_ages(self):
        import parser as event_parser

        self.assertEqual(event_parser._extract_min_price("от 1 500 ₽"), 1500)
        self.assertEqual(event_parser._extract_min_price("Билеты: 700 руб."), 700)
        self.assertEqual(event_parser._extract_min_price("Стоимость: 350"), 350)
        self.assertIsNone(event_parser._extract_min_price("Фестиваль 2026"))
        self.assertIsNone(event_parser._extract_min_price("Для детей от 12 лет"))

    def test_parse_ru_date_time(self):
        import parser as event_parser

        now_dt = datetime(2026, 12, 20, 12, 0, tzinfo=config.NOYABRSK_TZ)
        d, t = event_parser._parse_ru_date_time("5 января в 19:30", now_dt)
        self.assertEqual(d, "2027-01-05")
        self.assertEqual(t, "19:30")


if __name__ == "__main__":
    unittest.main()
