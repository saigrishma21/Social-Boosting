
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    Text,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from .database import Base


# --------------------------------------------------
# SOCIALBOOST USER MODEL
# --------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(String(120), nullable=False)

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    password_hash = Column(String(255), nullable=False)

    is_active = Column(Boolean, default=True, nullable=False)

    role = Column(String(30), default="user", nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    facebook_pages = relationship(
        "FacebookPage",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    facebook_oauth_states = relationship(
        "FacebookOAuthState",
        back_populates="user",
        cascade="all, delete-orphan"
    )


# --------------------------------------------------
# FACEBOOK PAGE MODEL
# --------------------------------------------------

class FacebookPage(Base):
    __tablename__ = "facebook_pages"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "page_id",
            name="uq_facebook_page_user_page"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    page_id = Column(String(100), nullable=False)

    page_name = Column(String(255), nullable=False)

    category = Column(String(255), nullable=True)

    encrypted_access_token = Column(Text, nullable=False)

    token_expires_at = Column(DateTime(timezone=True), nullable=True)

    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    user = relationship(
        "User",
        back_populates="facebook_pages"
    )


# --------------------------------------------------
# FACEBOOK OAUTH STATE MODEL
# --------------------------------------------------

class FacebookOAuthState(Base):
    __tablename__ = "facebook_oauth_states"

    state_hash = Column(
        String(64),
        primary_key=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )

    consumed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    user = relationship(
        "User",
        back_populates="facebook_oauth_states"
    )
