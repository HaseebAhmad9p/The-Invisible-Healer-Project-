from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, File, UploadFile, HTTPException, status

from ...services.storage.supabase_store import get_supabase_store

router = APIRouter(prefix="/uploads", tags=["admin-uploads"])

store = get_supabase_store()

# Allowed image types
ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
}

# Storage buckets
FOOD_IMAGES_BUCKET = "food-images"
BLOG_COVERS_BUCKET = "blog-covers"
VIDEO_THUMBNAILS_BUCKET = "video-thumbnails"
DOCTOR_PHOTOS_BUCKET = "doctor-photos"

# Maximum file size (5MB)
MAX_FILE_SIZE = 5 * 1024 * 1024


@router.post("/food-image")
async def upload_food_image(
    file: UploadFile = File(...),
    food_id: Optional[str] = None,
) -> dict[str, str]:
    """Upload a food image to Supabase Storage.

    Returns the public URL of the uploaded image.
    """
    # Validate content type
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"Invalid file type: {file.content_type}",
                "allowed_types": list(ALLOWED_CONTENT_TYPES.keys()),
            },
        )

    # Read file content
    content = await file.read()

    # Validate file size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"File too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)}MB",
            },
        )

    # Generate unique filename
    extension = ALLOWED_CONTENT_TYPES[file.content_type]
    if food_id:
        # Use food_id as filename for easy reference
        filename = f"{food_id}{extension}"
    else:
        # Generate random filename
        filename = f"{uuid.uuid4()}{extension}"

    # Upload to Supabase Storage
    public_url = store.upload_file(
        bucket=FOOD_IMAGES_BUCKET,
        path=filename,
        file_data=content,
        content_type=file.content_type,
    )

    if public_url is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to upload image"},
        )

    return {"url": public_url, "filename": filename}


@router.delete("/food-image/{filename}")
async def delete_food_image(filename: str) -> dict[str, str]:
    """Delete a food image from Supabase Storage."""
    success = store.delete_file(
        bucket=FOOD_IMAGES_BUCKET,
        path=filename,
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to delete image"},
        )

    return {"message": "Image deleted successfully"}


# ============================================
# BLOG COVER UPLOADS
# ============================================


@router.post("/blog-cover")
async def upload_blog_cover(
    file: UploadFile = File(...),
    blog_id: Optional[str] = None,
) -> dict[str, str]:
    """Upload a blog post cover image to Supabase Storage."""
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"Invalid file type: {file.content_type}",
                "allowed_types": list(ALLOWED_CONTENT_TYPES.keys()),
            },
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": f"File too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)}MB"},
        )

    extension = ALLOWED_CONTENT_TYPES[file.content_type]
    filename = f"{blog_id}{extension}" if blog_id else f"{uuid.uuid4()}{extension}"

    public_url = store.upload_file(
        bucket=BLOG_COVERS_BUCKET,
        path=filename,
        file_data=content,
        content_type=file.content_type,
    )

    if public_url is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to upload image"},
        )

    return {"url": public_url, "filename": filename}


@router.delete("/blog-cover/{filename}")
async def delete_blog_cover(filename: str) -> dict[str, str]:
    """Delete a blog cover image from Supabase Storage."""
    success = store.delete_file(bucket=BLOG_COVERS_BUCKET, path=filename)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to delete image"},
        )
    return {"message": "Image deleted successfully"}


# ============================================
# VIDEO THUMBNAIL UPLOADS
# ============================================


@router.post("/video-thumbnail")
async def upload_video_thumbnail(
    file: UploadFile = File(...),
    video_id: Optional[str] = None,
) -> dict[str, str]:
    """Upload a video thumbnail image to Supabase Storage."""
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"Invalid file type: {file.content_type}",
                "allowed_types": list(ALLOWED_CONTENT_TYPES.keys()),
            },
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": f"File too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)}MB"},
        )

    extension = ALLOWED_CONTENT_TYPES[file.content_type]
    filename = f"{video_id}{extension}" if video_id else f"{uuid.uuid4()}{extension}"

    public_url = store.upload_file(
        bucket=VIDEO_THUMBNAILS_BUCKET,
        path=filename,
        file_data=content,
        content_type=file.content_type,
    )

    if public_url is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to upload thumbnail"},
        )

    return {"url": public_url, "filename": filename}


@router.delete("/video-thumbnail/{filename}")
async def delete_video_thumbnail(filename: str) -> dict[str, str]:
    """Delete a video thumbnail from Supabase Storage."""
    success = store.delete_file(bucket=VIDEO_THUMBNAILS_BUCKET, path=filename)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to delete thumbnail"},
        )
    return {"message": "Thumbnail deleted successfully"}


# ============================================
# DOCTOR PHOTO UPLOADS
# ============================================


@router.post("/doctor-photo")
async def upload_doctor_photo(
    file: UploadFile = File(...),
    doctor_id: Optional[str] = None,
) -> dict[str, str]:
    """Upload a doctor profile photo to Supabase Storage."""
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"Invalid file type: {file.content_type}",
                "allowed_types": list(ALLOWED_CONTENT_TYPES.keys()),
            },
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": f"File too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)}MB"},
        )

    extension = ALLOWED_CONTENT_TYPES[file.content_type]
    filename = f"{doctor_id}{extension}" if doctor_id else f"{uuid.uuid4()}{extension}"

    public_url = store.upload_file(
        bucket=DOCTOR_PHOTOS_BUCKET,
        path=filename,
        file_data=content,
        content_type=file.content_type,
    )

    if public_url is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to upload photo"},
        )

    return {"url": public_url, "filename": filename}


@router.delete("/doctor-photo/{filename}")
async def delete_doctor_photo(filename: str) -> dict[str, str]:
    """Delete a doctor photo from Supabase Storage."""
    success = store.delete_file(bucket=DOCTOR_PHOTOS_BUCKET, path=filename)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": "Failed to delete photo"},
        )
    return {"message": "Photo deleted successfully"}
