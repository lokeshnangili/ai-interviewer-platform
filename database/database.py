
import os

from datetime import datetime

from dotenv import load_dotenv

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Boolean,
    inspect,
    text
)

from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    relationship
)


# ==========================================
# 1. ENVIRONMENT CONFIGURATION
# ==========================================

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./ai_interviewer.db"
)

# Normalize Render PostgreSQL connection URLs.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgres://",
        "postgresql+psycopg://",
        1
    )

elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    )


# ==========================================
# 2. DATABASE ENGINE
# ==========================================

engine_options = {
    "pool_pre_ping": True
}

if DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {
        "check_same_thread": False
    }

engine = create_engine(
    DATABASE_URL,
    **engine_options
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


# ==========================================
# 3. CANDIDATE TABLE
# ==========================================

class Candidate(Base):

    __tablename__ = "candidates"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    name = Column(
        String(100)
    )

    email = Column(
        String(150),
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )


# ==========================================
# 4. RESUME PROFILE TABLE
# ==========================================

class ResumeProfile(Base):

    """
    Stores extracted and user-edited resume profiles.
    """

    __tablename__ = "resume_profiles"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    filename = Column(
        String(255),
        nullable=False,
        unique=True,
        index=True
    )

    original_analysis = Column(
        Text,
        nullable=False
    )

    edited_profile = Column(
        Text,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


# ==========================================
# 5. INTERVIEW TABLE
# ==========================================

class Interview(Base):

    __tablename__ = "interviews"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    candidate_id = Column(
        Integer
    )

    job_role = Column(
        String(100)
    )

    experience_level = Column(
        String(50)
    )

    status = Column(
        String(50),
        default="in_progress"
    )

    overall_score = Column(
        Float,
        nullable=True
    )

    final_report = Column(
        Text,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    questions = relationship(
        "InterviewQuestion",
        back_populates="interview",
        cascade="all, delete-orphan",
        order_by="InterviewQuestion.question_number"
    )

    session = relationship(
        "InterviewSession",
        back_populates="interview",
        uselist=False,
        cascade="all, delete-orphan"
    )


# ==========================================
# 6. INTERVIEW SESSION TABLE
# ==========================================

class InterviewSession(Base):

    """
    Stores active interview engine state.

    Allows interview recovery after server restarts.
    """

    __tablename__ = "interview_sessions"

    session_id = Column(
        String(100),
        primary_key=True,
        index=True
    )

    interview_id = Column(
        Integer,
        ForeignKey("interviews.id"),
        nullable=False,
        unique=True,
        index=True
    )

    session_data = Column(
        Text,
        nullable=False
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    interview = relationship(
        "Interview",
        back_populates="session"
    )


# ==========================================
# 7. INTERVIEW QUESTIONS TABLE
# ==========================================

class InterviewQuestion(Base):

    __tablename__ = "interview_questions"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    interview_id = Column(
        Integer,
        ForeignKey("interviews.id"),
        nullable=False,
        index=True
    )

    question_number = Column(
        Integer,
        nullable=False
    )

    question_text = Column(
        Text,
        nullable=False
    )

    is_follow_up = Column(
        Boolean,
        nullable=False,
        default=False
    )

    parent_question_id = Column(
        Integer,
        ForeignKey("interview_questions.id"),
        nullable=True,
        index=True
    )

    follow_up_number = Column(
        Integer,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    interview = relationship(
        "Interview",
        back_populates="questions"
    )

    answer = relationship(
        "InterviewAnswer",
        back_populates="question",
        uselist=False,
        cascade="all, delete-orphan"
    )

    parent_question = relationship(
        "InterviewQuestion",
        remote_side=[id],
        back_populates="follow_up_questions",
        foreign_keys=[parent_question_id]
    )

    follow_up_questions = relationship(
        "InterviewQuestion",
        back_populates="parent_question",
        cascade="all, delete-orphan",
        foreign_keys=[parent_question_id],
        order_by="InterviewQuestion.follow_up_number"
    )

    __table_args__ = (

        UniqueConstraint(
            "interview_id",
            "question_number",
            name="unique_interview_question"
        ),

    )


# ==========================================
# 8. INTERVIEW ANSWERS TABLE
# ==========================================

class InterviewAnswer(Base):

    __tablename__ = "interview_answers"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    question_id = Column(
        Integer,
        ForeignKey("interview_questions.id"),
        nullable=False,
        unique=True,
        index=True
    )

    candidate_answer = Column(
        Text,
        nullable=True
    )

    score = Column(
        Float,
        nullable=True
    )

    evaluation = Column(
        Text,
        nullable=True
    )

    strengths = Column(
        Text,
        nullable=True
    )

    improvements = Column(
        Text,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    question = relationship(
        "InterviewQuestion",
        back_populates="answer"
    )


# ==========================================
# 9. SAFE DATABASE MIGRATION
# ==========================================

def migrate_database():

    """
    Adds missing follow-up columns.

    Supports both SQLite and PostgreSQL.
    Existing records are preserved.
    """

    inspector = inspect(engine)

    if not inspector.has_table("interview_questions"):
        return

    existing_columns = {
        column["name"]
        for column in inspector.get_columns(
            "interview_questions"
        )
    }

    migrations = {

        "is_follow_up": {
            "sqlite": """
                ALTER TABLE interview_questions
                ADD COLUMN is_follow_up BOOLEAN
                NOT NULL DEFAULT 0
            """,

            "postgresql": """
                ALTER TABLE interview_questions
                ADD COLUMN is_follow_up BOOLEAN
                NOT NULL DEFAULT FALSE
            """
        },

        "parent_question_id": {
            "sqlite": """
                ALTER TABLE interview_questions
                ADD COLUMN parent_question_id INTEGER
                REFERENCES interview_questions(id)
            """,

            "postgresql": """
                ALTER TABLE interview_questions
                ADD COLUMN parent_question_id INTEGER
                REFERENCES interview_questions(id)
            """
        },

        "follow_up_number": {
            "sqlite": """
                ALTER TABLE interview_questions
                ADD COLUMN follow_up_number INTEGER
            """,

            "postgresql": """
                ALTER TABLE interview_questions
                ADD COLUMN follow_up_number INTEGER
            """
        }

    }

    database_type = engine.dialect.name

    with engine.begin() as connection:

        for column_name, migration_sql in migrations.items():

            if column_name not in existing_columns:

                connection.execute(
                    text(
                        migration_sql[database_type]
                    )
                )

                print(
                    f"Database migration: Added {column_name}"
                )

    print("Database migration completed successfully!")


# ==========================================
# 10. CREATE DATABASE TABLES
# ==========================================

def create_tables():

    Base.metadata.create_all(
        bind=engine
    )

    migrate_database()

    print(
        f"Database connected successfully: {engine.dialect.name}"
    )

    print("Database tables verified:")

    print("- candidates")
    print("- resume_profiles")
    print("- interviews")
    print("- interview_sessions")
    print("- interview_questions")
    print("- interview_answers")

    print("Resume profile storage enabled!")
    print("Follow-up question support enabled!")
    print("Persistent session support enabled!")


# ==========================================
# 11. DATABASE DEPENDENCY
# ==========================================

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
