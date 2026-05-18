

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-a63b5166669f4361a2799f280211649f-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3NzkwODg3OTAsInAiOnsicm9hIjp7Im5zIjpbIjAxOWUzOWY0LTg4MDEtN2EwYy1iZmM5LTM0MGVkZjkxMjRiMSJdfSwicnciOnsibnMiOlsiMDE5ZTM5ZjQtODgwMS03YTBjLWJmYzktMzQwZWRmOTEyNGIxIl19fSwicmlkIjoiMDg5OTYzZTYtMjQ5NS00YzFmLTliNTYtOTM0NzhkOWYwMDliIn0.ztHebtygfpgdE2gfDNdXyCgLkYmc5wJ0TC2xLic_CvjzFEqNgGt7s7l6hhwzZ7Qnb1kg960MLshdUx3RvJWYDw",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

