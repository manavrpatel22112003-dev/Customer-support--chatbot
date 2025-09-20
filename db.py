from sqlalchemy import create_engine, Column, Integer, String, Boolean, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
from dotenv import load_dotenv
import os


load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    intent = Column(String(50))
    utterance = Column(Text)
    problem = Column(Text)
    entities = Column(JSONB)   # ✅ account_number, invoice_number, error_code all stored here
    urgent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(engine)

def create_ticket(name, intent, utterance, problem, entities, urgent):
    session = SessionLocal()
    ticket = Ticket(
        name=name,
        intent=intent,
        utterance=utterance,
        problem=problem,
        entities=entities,
        urgent=urgent
    )
    session.add(ticket)
    session.commit()
    session.refresh(ticket)
    session.close()
    return ticket.id

def get_all_tickets():
    session = SessionLocal()
    tickets = session.query(Ticket).all()
    result = []
    for t in tickets:
        result.append({
            "id": t.id,
            "name": t.name,
            "intent": t.intent,
            "utterance": t.utterance,
            "problem": t.problem,
            "entities": t.entities,   # ✅ will include account_number, invoice_number, error_code
            "urgent": t.urgent,
            "created_at": t.created_at
        })
    session.close()
    return result
