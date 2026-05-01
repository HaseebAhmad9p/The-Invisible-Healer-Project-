from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from .auth import require_admin_user
from .routes import (
    blog_posts,
    categories,
    consultations,
    doctors,
    food_categories,
    foods,
    health_issues,
    links,
    lookups,
    products,
    red_flags,
    remedies,
    runtime_config,
    symptoms,
    uploads,
    videos,
)
from .utils import is_admin_enabled


def require_admin_enabled() -> None:
    if not is_admin_enabled():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin_enabled), Depends(require_admin_user)],
)

# Existing routes
router.include_router(health_issues.router)
router.include_router(categories.router)
router.include_router(symptoms.router)
router.include_router(red_flags.router)
router.include_router(remedies.router)
router.include_router(products.router)
router.include_router(foods.router)
router.include_router(food_categories.router)
router.include_router(uploads.router)
router.include_router(lookups.router)
router.include_router(links.router)
router.include_router(runtime_config.router)

# New content routes
router.include_router(blog_posts.router)
router.include_router(videos.router)
router.include_router(doctors.router)
router.include_router(consultations.router)
