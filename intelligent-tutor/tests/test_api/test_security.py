"""Phase 17 : protection contre la force brute et en-têtes de sécurité."""

from app.core.rate_limit import LoginThrottle
from tests.test_api.conftest import register_and_login


class FakeClock:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def test_throttle_blocks_after_max_failures_then_expires():
    clock = FakeClock()
    t = LoginThrottle(max_per_account=3, max_per_ip=10, window_s=60, clock=clock)
    for _ in range(3):
        assert t.retry_after("1.2.3.4", "a@x.ma") == 0
        t.record_failure("1.2.3.4", "a@x.ma")
    assert t.retry_after("1.2.3.4", "A@X.MA") > 0          # bloqué (email insensible à la casse)
    assert t.retry_after("5.6.7.8", "a@x.ma") == 0          # la victime peut se connecter depuis son IP
    clock.t += 61
    assert t.retry_after("1.2.3.4", "a@x.ma") == 0          # fenêtre écoulée


def test_throttle_blocks_ip_trying_many_accounts():
    t = LoginThrottle(max_per_account=5, max_per_ip=4, window_s=60, clock=FakeClock())
    for i in range(4):
        t.record_failure("1.2.3.4", f"user{i}@x.ma")
    assert t.retry_after("1.2.3.4", "nouveau@x.ma") > 0


def test_success_resets_account_failures():
    t = LoginThrottle(max_per_account=2, max_per_ip=10, window_s=60, clock=FakeClock())
    t.record_failure("ip", "a@x.ma")
    t.record_success("ip", "a@x.ma")
    t.record_failure("ip", "a@x.ma")
    assert t.retry_after("ip", "a@x.ma") == 0


def test_login_brute_force_returns_429(client):
    register_and_login(client, "cible@emsi.ma", "BonMotDePasse1")
    for _ in range(5):
        r = client.post("/api/auth/login", data={"username": "cible@emsi.ma", "password": "Mauvais99"})
        assert r.status_code == 401
    r = client.post("/api/auth/login", data={"username": "cible@emsi.ma", "password": "BonMotDePasse1"})
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0   # même le bon mot de passe est refusé


def test_security_headers_on_api(client):
    r = client.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Cache-Control"] == "no-store"
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
