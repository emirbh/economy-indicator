import datetime

from economy_indicator import transforms


def _dates(n, start=(2025, 1, 1)):
    y, m, d = start
    out = []
    for i in range(n):
        month = (m - 1 + i) % 12 + 1
        year = y + (m - 1 + i) // 12
        out.append(datetime.date(year, month, d))
    return out


def test_level_passthrough():
    series = [(datetime.date(2026, 1, 1), 5.0)]
    assert transforms.apply("level", "monthly", series) == series


def test_mom_pct():
    dates = _dates(2)
    series = [(dates[0], 100.0), (dates[1], 101.0)]
    result = transforms.apply("mom_pct", "monthly", series)
    assert len(result) == 1
    assert result[0][0] == dates[1]
    assert round(result[0][1], 4) == 1.0


def test_yoy_pct_monthly_uses_12_period_lag():
    dates = _dates(13)
    series = [(d, 100.0 + i) for i, d in enumerate(dates)]
    result = transforms.apply("yoy_pct", "monthly", series)
    assert len(result) == 1
    assert result[0][0] == dates[12]
    expected = (112.0 / 100.0 - 1) * 100
    assert round(result[0][1], 4) == round(expected, 4)


def test_mom_diff_3m_avg():
    dates = _dates(4)
    series = [(dates[0], 100.0), (dates[1], 110.0), (dates[2], 130.0), (dates[3], 150.0)]
    result = transforms.apply("mom_diff_3m_avg", "monthly", series)
    # diffs: 10, 20, 20 -> rolling avg of window 3 over 3 diffs -> one point = mean(10,20,20)
    assert len(result) == 1
    assert round(result[0][1], 4) == round((10 + 20 + 20) / 3, 4)
