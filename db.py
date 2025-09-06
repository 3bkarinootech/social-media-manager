from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, BigInteger
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.sql import func

DATABASE_URL = "sqlite:///./social.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True)
    platform = Column(String, index=True)  # "facebook" | "instagram" | "youtube" | "tiktok"
    account_id = Column(String, index=True)  # platform-specific id
    username = Column(String, nullable=True)
    display_name = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    posts = relationship("Post", back_populates="account")

class Post(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True)
    platform = Column(String, index=True)
    account_id_fk = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    platform_post_id = Column(String, unique=True, index=True)
    title = Column(String, nullable=True)
    media_type = Column(String, nullable=True)  # video, image, reel, short, etc.
    url = Column(String, nullable=True)
    published_at = Column(DateTime(timezone=True), index=True)

    account = relationship("Account", back_populates="posts")
    metrics = relationship("Metric", back_populates="post", cascade="all, delete-orphan")

class Metric(Base):
    __tablename__ = "metrics"
    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id"))
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # common KPIs (nullable across platforms)
    views = Column(BigInteger, nullable=True)
    likes = Column(BigInteger, nullable=True)
    comments = Column(BigInteger, nullable=True)
    shares = Column(BigInteger, nullable=True)
    saves = Column(BigInteger, nullable=True)
    reach = Column(BigInteger, nullable=True)
    impressions = Column(BigInteger, nullable=True)

    post = relationship("Post", back_populates="metrics")
