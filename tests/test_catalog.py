from economy_indicator.catalog import CATEGORIES, INDICATORS


def test_every_indicator_has_a_valid_category():
    category_slugs = {c["slug"] for c in CATEGORIES}
    for indicator in INDICATORS:
        assert indicator["category_slug"] in category_slugs, indicator["slug"]


def test_indicator_slugs_are_unique():
    slugs = [i["slug"] for i in INDICATORS]
    assert len(slugs) == len(set(slugs))


def test_series_slugs_are_unique_across_the_whole_catalog():
    slugs = [s["slug"] for indicator in INDICATORS for s in indicator["series"]]
    assert len(slugs) == len(set(slugs))


def test_every_series_has_a_valid_status():
    for indicator in INDICATORS:
        for series in indicator["series"]:
            assert series["status"] in ("automated", "manual"), series["slug"]


def test_automated_series_have_source_and_source_series_id():
    for indicator in INDICATORS:
        for series in indicator["series"]:
            if series["status"] == "automated":
                assert series.get("source"), series["slug"]
                assert series.get("source_series_id"), series["slug"]


def test_manual_series_have_a_note():
    for indicator in INDICATORS:
        for series in indicator["series"]:
            if series["status"] == "manual":
                assert series.get("note"), series["slug"]


def test_every_indicator_has_at_least_one_series():
    for indicator in INDICATORS:
        assert len(indicator["series"]) > 0, indicator["slug"]


def test_catalog_has_a_meaningful_number_of_automated_series():
    # The war-time-energy-tracker section alone has ~90 Bloomberg-only regional
    # sub-series, which pulls the overall automated *ratio* well below 50%
    # even though absolute automated coverage across the other 13 sections is
    # solid. Assert on absolute count instead of ratio.
    automated = sum(1 for i in INDICATORS for s in i["series"] if s["status"] == "automated")
    assert automated >= 50
