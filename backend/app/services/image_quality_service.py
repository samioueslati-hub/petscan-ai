from dataclasses import dataclass
from io import BytesIO
from PIL import Image, ImageFilter, ImageStat, UnidentifiedImageError

from app.core.config import settings


@dataclass(frozen=True)
class ImageQualityResult:
    accepted: bool
    reason: str | None
    width: int | None
    height: int | None
    quality_score: float


class ImageQualityService:
    def inspect(self, image_bytes: bytes) -> ImageQualityResult:
        try:
            with Image.open(BytesIO(image_bytes)) as img:
                width, height = img.size
                if width < settings.min_image_width or height < settings.min_image_height:
                    return ImageQualityResult(False, "Image is too small for reliable screening.", width, height, 0.0)

                gray = img.convert("L")
                contrast = ImageStat.Stat(gray).stddev[0] / 64.0
                edges = gray.filter(ImageFilter.FIND_EDGES)
                edge_strength = ImageStat.Stat(edges).mean[0] / 32.0
                quality_score = max(0.0, min(1.0, (contrast * 0.55) + (edge_strength * 0.45)))

                if quality_score < settings.min_quality_score:
                    return ImageQualityResult(False, "Image appears blurry, dark, or low-detail.", width, height, quality_score)

                return ImageQualityResult(True, None, width, height, quality_score)
        except UnidentifiedImageError:
            return ImageQualityResult(False, "Uploaded file is not a valid image.", None, None, 0.0)
