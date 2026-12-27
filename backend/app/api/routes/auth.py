"""Authentication endpoints: signup, login, and profile."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.database.session import get_db
from app.models.entities import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    SignupRequest,
    UserProfile,
    UserPublic,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new fan account",
)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Create a new fan user (role is always 'fan' server-side) and issue a JWT."""
    normalized_email = payload.email.strip().lower()
    cleaned_name = payload.name.strip()
    if not cleaned_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Name cannot be blank.",
        )

    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Always force 'fan' role on public signup — never trust client-submitted roles
    user = User(
        name=cleaned_name,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role="fan",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role, email=user.email)
    return AuthResponse(token=token, user=UserPublic.model_validate(user))


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Authenticate user and issue JWT",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Verify email/password against bcrypt hash and return JWT + user object."""
    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(subject=user.id, role=user.role, email=user.email)
    return AuthResponse(token=token, user=UserPublic.model_validate(user))


@router.get("/me", response_model=UserProfile, summary="Get current authenticated profile")
def me(current_user: User = Depends(get_current_user)) -> UserProfile:
    """Return profile details for the authenticated user."""
    return UserProfile.model_validate(current_user)
