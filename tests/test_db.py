import datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from economy_indicator import catalog
from economy_indicator.models import Base, Category, Indicator, Observation, Series


@pytest.fixture()
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    s = SessionLocal()
    yield s
    s.close()


def test_seed_populates_all_categories_and_indicators(session):
    catalog.seed(session)
    session.commit()

    assert session.query(Category).count() == len(catalog.CATEGORIES)
    assert session.query(Indicator).count() == len(catalog.INDICATORS)
    expected_series = sum(len(i["series"]) for i in catalog.INDICATORS)
    assert session.query(Series).count() == expected_series


def test_seed_is_idempotent(session):
    catalog.seed(session)
    session.commit()
    catalog.seed(session)
    session.commit()

    assert session.query(Category).count() == len(catalog.CATEGORIES)
    assert session.query(Indicator).count() == len(catalog.INDICATORS)


def test_observation_upsert_replaces_value_on_conflict(session):
    catalog.seed(session)
    session.commit()

    series = session.execute(select(Series).where(Series.status == "automated")).scalars().first()
    obs = Observation(series_id=series.id, date=datetime.date(2026, 1, 1), value=1.0)
    session.add(obs)
    session.commit()

    # simulate an upsert: same series_id+date, new value
    existing = session.execute(
        select(Observation).where(Observation.series_id == series.id, Observation.date == datetime.date(2026, 1, 1))
    ).scalar_one()
    existing.value = 2.0
    session.commit()

    reloaded = session.execute(
        select(Observation).where(Observation.series_id == series.id, Observation.date == datetime.date(2026, 1, 1))
    ).scalar_one()
    assert reloaded.value == 2.0
