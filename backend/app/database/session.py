
from sqlalchemy import create_engine, event, inspect, text, Boolean, DateTime, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import get_settings

settings = get_settings()

is_sqlite = settings.DATABASE_URL.startswith("sqlite")
connect_args = {"check_same_thread": False} if is_sqlite else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    future=True,
)

if is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    future=True
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



def init_db():
    from app.models import models

    # Create tables that do not exist.
    Base.metadata.create_all(bind=engine)

    if not is_sqlite:
        return

    def get_default(column):
        if column.default is not None:
            value = column.default.arg

            if not callable(value):
                if isinstance(value, bool):
                    return "1" if value else "0"
                if isinstance(value, str):
                    return "'" + value.replace("'", "''") + "'"
                if isinstance(value, (int, float)):
                    return str(value)

        if isinstance(column.type, Boolean):
            return "0"
        if isinstance(column.type, DateTime):
            return "CURRENT_TIMESTAMP"
        if isinstance(column.type, Integer):
            return "0"
        if isinstance(column.type, String):
            return "''"

        return None

    with engine.begin() as connection:
        quote = engine.dialect.identifier_preparer.quote

        for table in Base.metadata.sorted_tables:
            inspector = inspect(connection)

            if table.name not in inspector.get_table_names():
                continue

            existing_columns = {
                col["name"]
                for col in inspector.get_columns(table.name)
            }

            for column in table.columns:
                if column.name in existing_columns:
                    continue

                # SQLite cannot safely add a missing primary key this way.
                if column.primary_key:
                    raise RuntimeError(
                        f"Cannot automatically migrate missing primary key: "
                        f"{table.name}.{column.name}"
                    )

                sql_type = column.type.compile(dialect=engine.dialect)
                default = get_default(column)

                definition = (
                    f"{quote(column.name)} {sql_type}"
                )

                if not column.nullable:
                    definition += " NOT NULL"

                if default is not None:
                    definition += f" DEFAULT {default}"
                elif not column.nullable:
                    raise RuntimeError(
                        f"Missing required default for "
                        f"{table.name}.{column.name}"
                    )

                connection.execute(
                    text(
                        f"ALTER TABLE {quote(table.name)} "
                        f"ADD COLUMN {definition}"
                    )
                )

                print(
                    f"Database migration: added "
                    f"{table.name}.{column.name}"
                )
