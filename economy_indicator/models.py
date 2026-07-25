import datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    sort_order: Mapped[int] = mapped_column(default=0)

    indicators: Mapped[list["Indicator"]] = relationship(
        back_populates="category", order_by="Indicator.sort_order"
    )


class Indicator(Base):
    __tablename__ = "indicators"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(96), unique=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    unit: Mapped[str] = mapped_column(String(64), default="")
    page_ref: Mapped[int] = mapped_column(default=0)
    sort_order: Mapped[int] = mapped_column(default=0)

    category: Mapped["Category"] = relationship(back_populates="indicators")
    series: Mapped[list["Series"]] = relationship(
        back_populates="indicator", order_by="Series.sort_order"
    )


class Series(Base):
    __tablename__ = "series"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True)
    indicator_id: Mapped[int] = mapped_column(ForeignKey("indicators.id"))
    label: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(16))  # "automated" | "manual"
    source: Mapped[str] = mapped_column(String(32), default="")
    source_series_id: Mapped[str] = mapped_column(String(128), default="")
    frequency: Mapped[str] = mapped_column(String(16), default="")
    transform: Mapped[str] = mapped_column(String(24), default="level")
    note: Mapped[str] = mapped_column(Text, default="")
    sort_order: Mapped[int] = mapped_column(default=0)

    indicator: Mapped["Indicator"] = relationship(back_populates="series")
    observations: Mapped[list["Observation"]] = relationship(
        back_populates="series", order_by="Observation.date"
    )


class Observation(Base):
    __tablename__ = "observations"
    __table_args__ = (UniqueConstraint("series_id", "date", name="uq_series_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    series_id: Mapped[int] = mapped_column(ForeignKey("series.id"))
    date: Mapped[datetime.date] = mapped_column(Date)
    value: Mapped[float]

    series: Mapped["Series"] = relationship(back_populates="observations")


class CollectionLog(Base):
    __tablename__ = "collection_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(32))
    run_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.utcnow
    )
    status: Mapped[str] = mapped_column(String(16))  # "success" | "partial" | "skipped" | "failed"
    message: Mapped[str] = mapped_column(Text, default="")
