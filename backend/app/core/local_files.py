"""Local image storage with constrained paths; source documents stay private."""
from pathlib import Path
import re
from .config import get_settings

BUCKETS = {"food-images", "blog-covers", "video-thumbnails", "doctor-photos"}
IMAGE_TYPES = {".jpg":"image/jpeg", ".jpeg":"image/jpeg", ".png":"image/png", ".webp":"image/webp", ".gif":"image/gif"}


def image_path(bucket: str, filename: str) -> Path:
    if bucket not in BUCKETS or not re.fullmatch(r"[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp|gif)", filename):
        raise ValueError("Invalid image storage path")
    root = Path(get_settings().LOCAL_UPLOADS_PATH).resolve()
    candidate = (root/bucket/filename).resolve()
    if not candidate.is_relative_to(root): raise ValueError("Invalid image storage path")
    return candidate


def save_image(bucket, filename, data, content_type):
    path = image_path(bucket, filename)
    if len(data) > 5*1024*1024 or IMAGE_TYPES[path.suffix] != content_type:
        raise ValueError("Invalid image size or type")
    signatures = {"image/jpeg":data.startswith(b"\xff\xd8\xff"), "image/png":data.startswith(b"\x89PNG\r\n\x1a\n"),
                  "image/gif":data.startswith((b"GIF87a", b"GIF89a")), "image/webp":data.startswith(b"RIFF") and data[8:12] == b"WEBP"}
    if not signatures.get(content_type): raise ValueError("Image signature does not match content type")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return f"/local-files/{bucket}/{filename}"
