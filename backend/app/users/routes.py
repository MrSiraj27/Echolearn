from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.limits import get_effective_limits
from app.core.security import get_current_user
from app.core.usage import rolling_quota_usage
from app.models import Document, Plan, User, Workspace
from app.study.review_routes import has_pending_reviews
from app.users.schemas import (
    MyUsageResponse,
    PreferencesResponse,
    PublicPlan,
    QuotaUsageItem,
    UpdatePreferencesRequest,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/plans", response_model=list[PublicPlan])
def list_public_plans(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Plan tiers for the in-app upgrade page — any authenticated user can see pricing,
    not just admins."""
    return db.query(Plan).order_by(Plan.price_monthly.asc().nulls_last()).all()


@router.get("/me/usage", response_model=MyUsageResponse)
def get_my_usage(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    effective = get_effective_limits(current_user)

    quotas = [QuotaUsageItem(**item) for item in rolling_quota_usage(db, current_user)]

    doc_count = db.query(Document).filter(Document.user_id == current_user.id).count()
    workspace_count = db.query(Workspace).filter(Workspace.user_id == current_user.id).count()
    quotas.append(
        QuotaUsageItem(key="max_documents", label="Documents", limit=effective.get("max_documents"), current_usage=doc_count)
    )
    quotas.append(
        QuotaUsageItem(
            key="max_workspaces", label="Workspaces", limit=effective.get("max_workspaces"), current_usage=workspace_count
        )
    )

    # Revision-sheet plan gates that aren't rolling counters (the monthly count is already
    # in the rolling quotas above): longest sheet allowed, and whether languages/weak spots are on.
    quotas.append(
        QuotaUsageItem(
            key="revision_sheet_max_pages",
            label="Revision sheet length (pages)",
            limit=effective.get("revision_sheet_max_pages"),
            current_usage=0,
        )
    )
    quotas.append(
        QuotaUsageItem(
            key="revision_sheet_advanced",
            label="Revision sheet languages & weak spots",
            limit=bool(effective.get("revision_sheet_advanced")),
            current_usage=0,
        )
    )

    # Tutor Mode plan gates that aren't rolling counters (sessions per week is already in the
    # rolling quotas above): longest session, and which levels/languages the plan allows.
    quotas.append(
        QuotaUsageItem(
            key="tutor_max_turns_per_session",
            label="Tutor turns per session",
            limit=effective.get("tutor_max_turns_per_session"),
            current_usage=0,
        )
    )
    quotas.append(
        QuotaUsageItem(
            key="tutor_levels_allowed",
            label="Tutor levels",
            limit=list(effective.get("tutor_levels_allowed") or []),
            current_usage=0,
        )
    )
    quotas.append(
        QuotaUsageItem(
            key="tutor_languages_allowed",
            label="Tutor languages",
            limit=list(effective.get("tutor_languages_allowed") or []),
            current_usage=0,
        )
    )

    return MyUsageResponse(
        plan_id=current_user.plan_id,
        plan_name=current_user.plan.name if current_user.plan else None,
        quotas=quotas,
        has_voice_sample=bool(current_user.cloned_voice_sample_hash),
        has_pending_reviews=has_pending_reviews(db, current_user),
        preferred_language=current_user.preferred_language or "en",
    )


@router.patch("/me/preferences", response_model=PreferencesResponse)
def update_my_preferences(
    payload: UpdatePreferencesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Currently just the language new answers are auto-explained in."""
    current_user.preferred_language = payload.preferred_language.value
    db.commit()
    return PreferencesResponse(preferred_language=payload.preferred_language)


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    """The signed-in user's own profile basics, for the app shell (greeting, avatar, menu)."""
    return {
        "id": str(current_user.id),
        "name": current_user.name,
        "email": current_user.email,
        "plan_name": current_user.plan.name if current_user.plan else None,
        "is_admin": bool(current_user.is_admin),
        "is_teacher": bool(current_user.is_teacher),
    }

