from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Configuración con tu contraseña
SQLALCHEMY_DATABASE_URL = "postgresql://postgres:123456@localhost:5432/gestion_dominios"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()