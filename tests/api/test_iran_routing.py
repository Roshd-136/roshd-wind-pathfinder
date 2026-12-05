"""مسیریابی سراسری — دیگر مبدأ/مقصد خارج از خراسان نباید به دالان بچسبد.

پیش از این گراف فقط روی ``CORRIDOR_BBOX`` (مشهد–سبزوار) ساخته می‌شد؛ هر
درخواست خارج از آن به نزدیک‌ترین گرهٔ شرقی اسنپ می‌شد و مسیر تهران→اصفهان
از کنار مشهد می‌گذشت. این آزمون قفل می‌کند که مسیر درون کادر خودش بماند.

آزمون دوم مقیاس نرم‌کردن را قفل می‌کند: گراف ملی روی شبکهٔ ۰.۵° است و
بودجهٔ نرم‌کردن باید با گام همان شبکه مقیاس بخورد. با بودجهٔ قدیمی
(۲.۵ کیلومتر، مناسب گراف ریز خراسان) گوشه‌های مسیر در نمای ملی همچنان
«شکستگی» دیده می‌شدند.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app
from pathfinding.cost import initial_bearing_deg
from preprocessing.consistency import haversine_km

client = TestClient(app)


def _route(origin: tuple[float, float], destination: tuple[float, float]) -> dict:
    response = client.post(
        "/v1/routes",
        json={
            "origin": {"lat": origin[0], "lon": origin[1]},
            "destination": {"lat": destination[0], "lon": destination[1]},
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture(scope="module")
def tehran_isfahan_route() -> dict:
    """یک مسیر ملی مشترک بین آزمون‌ها — محاسبهٔ دوباره گران است."""
    return _route((35.6892, 51.389), (32.4279, 53.688))


@pytest.fixture(scope="module")
def shiraz_yazd_route() -> dict:
    """مسیری که با بودجهٔ قدیمی تیزترین قلاب انتهایی را داشت."""
    return _route((29.5918, 52.5837), (31.8974, 54.3569))


def _max_turn_deg_per_km(path: list[dict]) -> float:
    """بیشترین نرخ چرخش محلی بین سه نمونهٔ متوالی مسیر."""
    worst = 0.0
    for first, middle, last in zip(path, path[1:], path[2:], strict=False):
        leg_km = haversine_km(
            middle["lat"], middle["lon"], last["lat"], last["lon"]
        )
        if leg_km <= 0.0:
            continue
        bearing_in = initial_bearing_deg(
            first["lat"], first["lon"], middle["lat"], middle["lon"]
        )
        bearing_out = initial_bearing_deg(
            middle["lat"], middle["lon"], last["lat"], last["lon"]
        )
        turn_deg = abs((bearing_out - bearing_in + 540.0) % 360.0 - 180.0)
        worst = max(worst, turn_deg / leg_km)
    return worst


def test_route_outside_khorasan_stays_in_its_own_region(
    tehran_isfahan_route: dict,
) -> None:
    """تهران→اصفهان نباید از طولِ دالان مشهد–سبزوار (>۵۷°) عبور کند."""
    path = tehran_isfahan_route["path"]
    assert path, "مسیر خالی است"
    assert max(point["lon"] for point in path) < 56.0
    assert min(point["lon"] for point in path) >= 51.0
    assert min(point["lat"] for point in path) >= 32.0
    assert max(point["lat"] for point in path) <= 36.5


def test_national_route_is_a_curve_not_a_polyline(
    tehran_isfahan_route: dict,
) -> None:
    """گره‌های ۰.۵° نباید به خط شکستهٔ چندپاره تبدیل شوند.

    گراف ملی درشت است؛ اگر نرم‌کردن با همان مقیاس گراف ریز (۲.۵ کیلومتر)
    انجام شود، گوشهٔ ۴۰درجه در نمای ۵۰۰ کیلومتری همچنان «شکستگی» دیده
    می‌شود. این آزمون نرخ چرخش محلی را می‌سنجد.
    """
    path = tehran_isfahan_route["path"]
    assert len(path) > 100, "مسیر باید با گام ریز نمونه‌برداری شده باشد"
    worst = _max_turn_deg_per_km(path)
    assert worst < 1.5, f"تیزترین چرخش {worst:.2f}°/km است"


def test_national_route_has_no_concentrated_endpoint_hook(
    shiraz_yazd_route: dict,
) -> None:
    """قلاب انتهایی مسیر شیراز→یزد نباید به یک شکستگی تیز تبدیل شود.

    با بودجهٔ ۲.۵ کیلومتری، همین مسیر (معیار پیش‌فرض «متعادل») در
    نزدیکی یزد یک چرخش ۳۵درجه‌ای در یک نمونه داشت — یعنی حدود
    ۷۰°/km. مقیاس ملی آن را به کمانی پیوسته با حداکثر حدود ۱۲°/km
    تبدیل می‌کند. سقف ۲۰°/km رفتار قدیمی را رد می‌کند و هم‌زمان به
    تغییرات جزئی باد/گراف اجازهٔ مانور می‌دهد.
    """
    path = shiraz_yazd_route["path"]
    assert len(path) > 100, "مسیر باید با گام ریز نمونه‌برداری شده باشد"
    worst = _max_turn_deg_per_km(path)
    assert worst < 20.0, f"تیزترین چرخش {worst:.2f}°/km است"
