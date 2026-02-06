from sqlalchemy import Column, String, Integer, JSON, Boolean, DateTime, Float, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.sql import func

class Base(DeclarativeBase):
    pass

class ValidatedClan(Base):
    __tablename__ = "validated_clans"
    tag = Column(String, primary_key=True)
    name = Column(String)
    level = Column(Integer)
    members = Column(Integer)
    war_league_id = Column(Integer, index=True)
    location_id = Column(Integer, index=True)
    
    # NEW: Stores {"16": 4, "15": 10}
    th_distribution = Column(JSON, nullable=True)
    
    is_8_digit = Column(Boolean, default=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class CWLGroup(Base):
    __tablename__ = "cwl_groups"
    id = Column(Integer, primary_key=True, autoincrement=True)
    season = Column(String, index=True)
    source_clan_tag = Column(String, ForeignKey("validated_clans.tag"), index=True)
    data = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class CWLStanding(Base):
    __tablename__ = "cwl_standings"
    id = Column(Integer, primary_key=True, autoincrement=True)
    season = Column(String, index=True)
    clan_tag = Column(String, index=True)
    clan_name = Column(String)
    stars = Column(Integer)
    destruction = Column(Float)
    rank = Column(Integer)
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

Index("idx_standings_season_tag", CWLStanding.season, CWLStanding.clan_tag)
