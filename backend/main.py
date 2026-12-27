from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import SessionLocal, init_db
from app.models.models import User
from app.simulator.engine import simulator

settings = get_settings()


def bootstrap_admin():
    if not settings.ADMIN_BOOTSTRAP_EMAIL or not settings.ADMIN_BOOTSTRAP_PASSWORD:
        return

    db = SessionLocal()

    try:
        email = settings.ADMIN_BOOTSTRAP_EMAIL.strip().lower()

        existing = db.query(User).filter(User.email == email).first()

        if existing:
            existing.name = settings.ADMIN_BOOTSTRAP_NAME
            existing.password_hash = hash_password(
                settings.ADMIN_BOOTSTRAP_PASSWORD
            )
            existing.role = "admin"

            print("Admin account updated successfully.")

        else:
            admin = User(
                name=settings.ADMIN_BOOTSTRAP_NAME,
                email=email,
                password_hash=hash_password(
                    settings.ADMIN_BOOTSTRAP_PASSWORD
                ),
                role="admin",
            )

            db.add(admin)

            print("Admin account created successfully.")

        db.commit()

    except Exception as e:
        db.rollback()
        print("Admin bootstrap failed:", e)
        raise

    finally:
        db.close()



@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    bootstrap_admin()
    db = SessionLocal()
    try:
        simulator.ensure_demo_match(db, settings.DEFAULT_MATCH_ID)
        simulator.seed_additional_matches(db)
    finally:
        db.close()
    if settings.SIMULATOR_AUTO_START:
        simulator.start()
    yield
    await simulator.stop()


app = FastAPI(
    title="Krikbuzz Live API",
    description="AI-Powered Real-Time Cricket Match Centre (Demo Simulation Backend)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
