from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy import JSON
from sqlalchemy.sql import func

from backend.db.database import Base


class ScanHistory(Base):
    __tablename__ = "scan_history"

    id = Column(Integer, primary_key=True, index=True)

    product_name = Column(String(200), nullable=False)

    ingredients_text = Column(Text, nullable=True)

    extracted_ingredients = Column(JSON, nullable=True)

    nutrition_details = Column(JSON, nullable=True)

    dietary_preferences = Column(JSON, nullable=True)

    analysis_result = Column(JSON, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class ProductAnalysisCache(Base):
    __tablename__ = "product_analysis_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(64), unique=True, index=True, nullable=False)
    analysis_result = Column(JSON, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class AISummaryCache(Base):
    __tablename__ = "ai_summary_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String(64), unique=True, index=True, nullable=False)
    kind = Column(String(40), nullable=False)
    summary = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
