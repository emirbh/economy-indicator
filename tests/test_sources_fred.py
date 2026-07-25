import datetime
from unittest.mock import patch

import pytest

from economy_indicator.sources import fred
from economy_indicator.sources.base import SourceUnavailable

VALID_CSV = "observation_date,UNRATE\n2026-01-01,4.0\n2026-02-01,4.1\n2026-03-01,.\n"


class FakeResponse:
    def __init__(self, text, status_code):
        self.text = text
        self.status_code = status_code


def test_fetch_parses_valid_csv_and_skips_missing_values():
    with patch("economy_indicator.sources.fred.requests.get", return_value=FakeResponse(VALID_CSV, 200)):
        result = fred.fetch("UNRATE")
    assert result == [(datetime.date(2026, 1, 1), 4.0), (datetime.date(2026, 2, 1), 4.1)]


def test_fetch_raises_on_404():
    with patch("economy_indicator.sources.fred.requests.get",
               return_value=FakeResponse("<html>not found</html>", 404)):
        with pytest.raises(SourceUnavailable):
            fred.fetch("TOTALLYFAKEID")


def test_fetch_raises_on_network_error():
    import requests

    with patch("economy_indicator.sources.fred.requests.get", side_effect=requests.RequestException("boom")):
        with pytest.raises(SourceUnavailable):
            fred.fetch("UNRATE")
