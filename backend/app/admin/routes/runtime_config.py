from __future__ import annotations

from fastapi import APIRouter

from ...schemas.admin.runtime import FollowupPolicyConfig, FollowupPolicyUpdate
from ...services.runtime_config_service import get_followup_policy, update_followup_policy

router = APIRouter(prefix="/runtime-config", tags=["admin-runtime-config"])


@router.get("/followup-policy", response_model=FollowupPolicyConfig)
def get_followup_policy_config() -> FollowupPolicyConfig:
    data = get_followup_policy(force_refresh=True)
    return FollowupPolicyConfig(**data)


@router.put("/followup-policy", response_model=FollowupPolicyConfig)
def update_followup_policy_config(payload: FollowupPolicyUpdate) -> FollowupPolicyConfig:
    data = update_followup_policy(payload.model_dump(exclude_none=True))
    return FollowupPolicyConfig(**data)

