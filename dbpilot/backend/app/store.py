"""App metadata (connections, query history) in a local SQLite file."""
import json
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Boolean, create_engine, select, delete, desc
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import settings
from .crypto import encrypt, decrypt

Base = declarative_base()
_engine = create_engine(f"sqlite:///{settings.data_dir / 'dbpilot_app.db'}", connect_args={"check_same_thread": False})
Session = sessionmaker(_engine, expire_on_commit=False)
_now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")


class Connection(Base):
    __tablename__ = "connections"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    dialect = Column(String(20), nullable=False)
    params = Column(Text, nullable=False)  # Fernet-encrypted JSON
    created_at = Column(String(40), default=_now)


class History(Base):
    __tablename__ = "history"
    id = Column(Integer, primary_key=True)
    connection_id = Column(Integer, index=True)
    conversation_id = Column(String(40), index=True)
    question = Column(Text)
    sql = Column(Text)
    ok = Column(Boolean, default=False)
    row_count = Column(Integer, default=0)
    payload = Column(Text)  # full JSON response for restoring the chat
    created_at = Column(String(40), default=_now)


Base.metadata.create_all(_engine)


def add_connection(name, dialect, params) -> Connection:
    with Session() as s:
        c = Connection(name=name, dialect=dialect, params=encrypt(json.dumps(params)))
        s.add(c); s.commit()
        return c


def list_connections() -> list[Connection]:
    with Session() as s:
        return list(s.scalars(select(Connection).order_by(Connection.id)))


def get_connection(cid: int) -> Connection | None:
    with Session() as s:
        return s.get(Connection, cid)


def conn_params(c: Connection) -> dict:
    return json.loads(decrypt(c.params))


def delete_connection(cid: int) -> bool:
    with Session() as s:
        n = s.execute(delete(Connection).where(Connection.id == cid)).rowcount
        s.execute(delete(History).where(History.connection_id == cid))
        s.commit()
        return bool(n)


def add_history(connection_id, conversation_id, question, sql, ok, row_count, payload) -> History:
    with Session() as s:
        h = History(connection_id=connection_id, conversation_id=conversation_id, question=question, sql=sql,
                    ok=ok, row_count=row_count, payload=json.dumps(payload, default=str))
        s.add(h); s.commit()
        return h


def list_history(connection_id=None, conversation_id=None, limit=100, ascending=False) -> list[History]:
    with Session() as s:
        q = select(History)
        if connection_id is not None:
            q = q.where(History.connection_id == connection_id)
        if conversation_id:
            q = q.where(History.conversation_id == conversation_id)
        q = q.order_by(History.id if ascending else desc(History.id)).limit(limit)
        return list(s.scalars(q))


def get_history(hid: int) -> History | None:
    with Session() as s:
        return s.get(History, hid)


def delete_history(hid: int) -> bool:
    with Session() as s:
        n = s.execute(delete(History).where(History.id == hid)).rowcount
        s.commit()
        return bool(n)


def clear_history(connection_id: int) -> None:
    with Session() as s:
        s.execute(delete(History).where(History.connection_id == connection_id)); s.commit()
