
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

ALLOWED_IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp']

image_file_validator = FileExtensionValidator(
    allowed_extensions=ALLOWED_IMAGE_EXTENSIONS,
    message='Please upload a JPG, PNG, or WebP image.',
)

IMAGE_HELP_TEXT = (
    'Upload a photo from Admin. It appears on the website automatically. '
    'JPG, PNG or WebP, max 5 MB.'
)


def validate_image_file_size(file):
    if not file or not getattr(file, 'size', None):
        return
    max_bytes = 5 * 1024 * 1024
    if file.size > max_bytes:
        raise ValidationError('Image must be 5 MB or smaller.')


def validate_tourism_image(file):
    """Skip empty/cleared fields; otherwise check type and size."""
    if not file or not getattr(file, 'name', None):
        return
    image_file_validator(file)
    validate_image_file_size(file)


def resolve_image_url(image_field, fallback_static_path=None):
    """Return the uploaded media URL only from the existing database image path and media files."""
    if image_field:
        try:
            url = image_field.url
            if url:
                return url
        except (ValueError, OSError):
            pass
    return ''
