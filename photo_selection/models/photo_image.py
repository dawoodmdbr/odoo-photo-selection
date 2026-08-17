import base64
import binascii
import io

from PIL import Image as PILImage

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

# Security review §3: server-side upload validation. Reject files above this
# size (bytes) or whose actual bytes don't match an allowed image MIME type.
# Tune here rather than scattering magic numbers through the code.
MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_IMAGE_MIME_TYPES = {
    'image/jpeg',
    'image/png',
    'image/webp',
    'image/gif',
}
_PIL_FORMAT_TO_MIMETYPE = {
    'JPEG': 'image/jpeg',
    'PNG': 'image/png',
    'WEBP': 'image/webp',
    'GIF': 'image/gif',
}


def detect_image_mimetype(image_base64):
    """Detect the real MIME type of a base64-encoded image from its bytes.

    Inspects the actual decoded image (via Pillow, an existing Odoo
    dependency) rather than trusting a client-supplied filename/extension.
    Returns None if the data can't be decoded/identified so callers can
    fail closed on corrupt or unreadable data (security review §3).
    """
    if not image_base64:
        return None
    try:
        decoded = base64.b64decode(image_base64, validate=True)
    except (binascii.Error, ValueError):
        return None
    try:
        with PILImage.open(io.BytesIO(decoded)) as img:
            img.verify()
            fmt = (img.format or '').upper()
    except Exception:
        return None
    return _PIL_FORMAT_TO_MIMETYPE.get(fmt)


class PhotoImage(models.Model):
    _name = 'photo.image'
    _description = 'Photo Image'
    _order = 'sequence, id'

    session_id = fields.Many2one('photo.session', string='Session', required=True)

    name = fields.Char(string='Photo Name')
    sequence = fields.Integer(string='Sequence', default=10)

    image = fields.Binary(string='Image', attachment=True, required=True)

    marked_for_print = fields.Boolean(string='Marked for Print', default=False)
    marked_for_photobook = fields.Boolean(string='Marked for Photobook', default=False)

    uploaded_by = fields.Many2one('res.users', string='Uploaded by', default=lambda self: self.env.user)
    upload_date = fields.Datetime(string='Upload Date', default=fields.Datetime.now)

    @api.constrains('image')
    def _check_image_upload(self):
        """Reject oversized files and disallowed MIME types on upload.

        Security review §3: client-supplied filenames/extensions are not
        trustworthy, so the MIME type is detected from the actual decoded
        bytes. Detection failure (corrupt/unreadable data) is treated as a
        rejection rather than being allowed through (fail closed).
        """
        for record in self:
            if not record.image:
                continue

            try:
                raw_size = len(base64.b64decode(record.image, validate=True))
            except (binascii.Error, ValueError):
                raise ValidationError(_('The uploaded file could not be read as valid image data.'))

            if raw_size > MAX_IMAGE_SIZE_BYTES:
                raise ValidationError(_(
                    'The uploaded photo exceeds the maximum allowed size of %s MB.'
                ) % (MAX_IMAGE_SIZE_BYTES // (1024 * 1024)))

            mimetype = detect_image_mimetype(record.image)
            if mimetype not in ALLOWED_IMAGE_MIME_TYPES:
                raise ValidationError(_(
                    'Unsupported image type. Allowed formats: JPEG, PNG, WEBP, GIF.'
                ))
