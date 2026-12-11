from backend.db.database import Base, engine
from backend.db import models


def initialize_database():
    Base.metadata.create_all(bind=engine)
    print("LifeLens database tables created successfully.")


if __name__ == "__main__":
    initialize_database()