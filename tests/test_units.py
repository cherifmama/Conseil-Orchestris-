from orchestris_api.config import Settings
from orchestris_api.ratelimit import RateLimiter


def test_ratelimiter_window():
    rl = RateLimiter(2, window_seconds=10)
    assert rl.check("a", now=0)[0] and rl.check("a", now=1)[0]
    allowed, wait = rl.check("a", now=2)
    assert not allowed and wait == 8
    assert rl.check("a", now=10.5)[0]


def test_settings_from_env():
    s = Settings.from_env(
        {"ALLOWED_ORIGINS": "https://a.ca, https://b.ca", "TRUST_PROXY": "true", "RATE_LIMIT_PER_HOUR": "9"}
    )
    assert s.allowed_origins == ("https://a.ca", "https://b.ca")
    assert s.trust_proxy is True and s.rate_limit_per_hour == 9
    assert Settings.from_env({}).trust_proxy is False


def test_notification_skipped_without_smtp(valid_payload):
    from orchestris_api.db import ContactRecord
    from orchestris_api.notifications import send_notification

    rec = ContactRecord(1, "now", "A B", "", "a@b.ca", "", "autre", "x" * 12)
    send_notification(Settings(), rec)  # ne doit rien lever
