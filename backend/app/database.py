import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# This is the "Phone Number" for our database. 
# It tells Python to use the 'db' service we created in Docker.
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/face_detection_db")

# The Engine is the core that handles the connection
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# This creates a "Session" which is like a single conversation with the database
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base is a class that our database models will inherit from
Base = declarative_base()

# Helper function to get a database session and close it when done
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
