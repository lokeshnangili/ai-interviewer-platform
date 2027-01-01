
from pathlib import Path

from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    select,
    text,
)

# Import the PostgreSQL engine and models from your project
from database.database import engine as target_engine, Base


# ==========================================
# 1. SOURCE SQLITE DATABASE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
SQLITE_PATH = BASE_DIR / "ai_interviewer.db"

if not SQLITE_PATH.exists():
    raise FileNotFoundError(
        f"SQLite database not found: {SQLITE_PATH}"
    )

source_engine = create_engine(
    f"sqlite:///{SQLITE_PATH.as_posix()}"
)


# ==========================================
# 2. TABLE MIGRATION ORDER
# ==========================================

TABLE_ORDER = [
    "candidates",
    "resume_profiles",
    "interviews",
    "interview_questions",
    "interview_answers",
    "interview_sessions",
]

INTEGER_ID_TABLES = [
    "candidates",
    "resume_profiles",
    "interviews",
    "interview_questions",
    "interview_answers",
]


# ==========================================
# 3. MAIN MIGRATION
# ==========================================

def migrate():

    if target_engine.dialect.name != "postgresql":
        raise RuntimeError(
            "Destination database is not PostgreSQL. "
            "Check DATABASE_URL in .env."
        )

    print("\nConnecting to databases...")

    print("Source: SQLite")
    print("Destination: PostgreSQL")

    metadata = Base.metadata

    # Create destination tables if they do not exist.
    metadata.create_all(target_engine)

    # Verify all expected tables exist.
    inspector_tables = set(
        __import__("sqlalchemy").inspect(
            target_engine
        ).get_table_names()
    )

    for table_name in TABLE_ORDER:
        if table_name not in inspector_tables:
            raise RuntimeError(
                f"Destination table missing: {table_name}"
            )

    # Load source records.
    source_metadata = MetaData()

    source_metadata.reflect(
        bind=source_engine,
        only=TABLE_ORDER
    )

    source_tables = {
        name: Table(
            name,
            source_metadata,
            autoload_with=source_engine
        )
        for name in TABLE_ORDER
    }

    records = {}

    with source_engine.connect() as source_connection:

        for table_name in TABLE_ORDER:

            table = source_tables[table_name]

            records[table_name] = [
                dict(row)
                for row in source_connection.execute(
                    select(table)
                ).mappings().all()
            ]

    # ======================================
    # 4. CHECK DESTINATION IS EMPTY
    # ======================================

    print("\nChecking PostgreSQL destination...")

    with target_engine.connect() as connection:

        for table_name in TABLE_ORDER:

            table = metadata.tables[table_name]

            count = connection.execute(
                select(text("COUNT(*)")).select_from(table)
            ).scalar_one()

            if count != 0:
                raise RuntimeError(
                    f"Destination table '{table_name}' "
                    f"already contains {count} records. "
                    "Migration stopped to prevent duplicates."
                )

    print("All destination tables are empty.")

    # ======================================
    # 5. TRANSFER RECORDS
    # ======================================

    print("\nStarting migration...")

    with target_engine.begin() as connection:

        # Insert tables in dependency order.
        for table_name in TABLE_ORDER:

            table = metadata.tables[table_name]
            rows = records[table_name]

            if not rows:
                print(f"{table_name}: 0 records")
                continue

            # Temporarily remove parent references.
            # We restore them after all questions are inserted.
            if table_name == "interview_questions":

                rows_to_insert = []

                for row in rows:

                    new_row = row.copy()

                    new_row["parent_question_id"] = None

                    rows_to_insert.append(new_row)

                connection.execute(
                    table.insert(),
                    rows_to_insert
                )

            else:

                connection.execute(
                    table.insert(),
                    rows
                )

            print(
                f"{table_name}: {len(rows)} records transferred"
            )

        # Restore self-referencing follow-up relationships.
        question_table = metadata.tables[
            "interview_questions"
        ]

        for row in records["interview_questions"]:

            parent_id = row.get("parent_question_id")

            if parent_id is not None:

                connection.execute(
                    question_table.update()
                    .where(
                        question_table.c.id == row["id"]
                    )
                    .values(
                        parent_question_id=parent_id
                    )
                )

        # ==================================
        # 6. RESET POSTGRESQL ID SEQUENCES
        # ==================================

        for table_name in INTEGER_ID_TABLES:

            query = text(f"""
                SELECT setval(
                    pg_get_serial_sequence(
                        :table_name,
                        'id'
                    ),
                    COALESCE(MAX(id), 1),
                    MAX(id) IS NOT NULL
                )
                FROM "{table_name}"
            """)

            connection.execute(
                query,
                {"table_name": table_name}
            )

    # ======================================
    # 7. VERIFY MIGRATION
    # ======================================

    print("\nVerifying migrated records...")

    success = True

    with target_engine.connect() as connection:

        for table_name in TABLE_ORDER:

            table = metadata.tables[table_name]

            destination_count = connection.execute(
                select(text("COUNT(*)")).select_from(table)
            ).scalar_one()

            source_count = len(records[table_name])

            print(
                f"{table_name}: "
                f"SQLite={source_count}, "
                f"PostgreSQL={destination_count}"
            )

            if source_count != destination_count:
                success = False

    print("\n===================================")

    if success:
        print("MIGRATION COMPLETED SUCCESSFULLY!")
        print("All record counts match.")
    else:
        raise RuntimeError(
            "Migration verification failed. "
            "Check the database counts."
        )

    print("===================================")


# ==========================================
# 8. RUN
# ==========================================

if __name__ == "__main__":

    try:
        migrate()

    except Exception as error:

        print("\nMIGRATION FAILED!")
        print("Error:", error)

        raise

    finally:

        source_engine.dispose()
        target_engine.dispose()
