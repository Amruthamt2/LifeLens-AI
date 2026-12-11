from sqlalchemy.orm import Session

from backend.db.database import SessionLocal
from backend.db.models import ScanHistory, ProductAnalysisCache, AISummaryCache


def save_scan_history(analysis, dietary_preferences):
    db: Session = SessionLocal()

    try:
        record = ScanHistory(
            product_name=analysis["name"],
            ingredients_text=analysis.get("ingredients_text"),
            extracted_ingredients=analysis.get("extracted_ingredients"),
            nutrition_details=analysis.get("nutrition_per_100g"),
            dietary_preferences=dietary_preferences,
            analysis_result=analysis,
        )

        db.add(record)
        db.commit()
        db.refresh(record)

        return record.id

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def get_scan_history(limit=50):
    db: Session = SessionLocal()

    try:
        records = (
            db.query(ScanHistory)
            .order_by(ScanHistory.id.desc())
            .limit(limit)
            .all()
        )

        return [
            {
                "id": record.id,
                "product_name": record.product_name,
                "ingredients_text": record.ingredients_text,
                "extracted_ingredients": record.extracted_ingredients,
                "nutrition_details": record.nutrition_details,
                "dietary_preferences": record.dietary_preferences,
                "analysis_result": record.analysis_result,
                "created_at": record.created_at.isoformat()
                if record.created_at else None,
            }
            for record in records
        ]

    finally:
        db.close()

def get_product_analysis_cache(cache_key):
    """Return a previously saved product analysis, or None on a cache miss."""
    db: Session = SessionLocal()
    try:
        record = (
            db.query(ProductAnalysisCache)
            .filter(ProductAnalysisCache.cache_key == cache_key)
            .first()
        )
        return record.analysis_result if record else None
    finally:
        db.close()


def save_product_analysis_cache(cache_key, analysis):
    """Insert or refresh a cached product analysis."""
    db: Session = SessionLocal()
    try:
        record = (
            db.query(ProductAnalysisCache)
            .filter(ProductAnalysisCache.cache_key == cache_key)
            .first()
        )
        if record:
            record.analysis_result = analysis
        else:
            record = ProductAnalysisCache(
                cache_key=cache_key,
                analysis_result=analysis,
            )
            db.add(record)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_ai_summary_cache(cache_key):
    """Return a previously generated AI summary, or None on a cache miss."""
    db: Session = SessionLocal()
    try:
        record = (
            db.query(AISummaryCache)
            .filter(AISummaryCache.cache_key == cache_key)
            .first()
        )
        return record.summary if record else None
    finally:
        db.close()


def save_ai_summary_cache(cache_key, kind, summary):
    """Persist a successfully generated AI summary."""
    db: Session = SessionLocal()
    try:
        record = (
            db.query(AISummaryCache)
            .filter(AISummaryCache.cache_key == cache_key)
            .first()
        )
        if record:
            record.summary = summary
            record.kind = kind
        else:
            db.add(AISummaryCache(
                cache_key=cache_key,
                kind=kind,
                summary=summary,
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
