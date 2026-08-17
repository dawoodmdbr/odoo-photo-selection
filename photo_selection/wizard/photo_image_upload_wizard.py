from odoo import models, fields

class PhotoImageUploadWizard(models.TransientModel):
    _name = 'photo.image.upload.wizard'
    _description = 'Bulk Upload Photos'
    
    session_id = fields.Many2one('photo.session', string='Session', required=True)
    attachment_ids = fields.Many2many('ir.attachment', string='Photos')
    
    def action_upload(self):
        """Copy each uploaded attachment into a photo.image record.

        Security review §10: the many2many_binary widget creates its own
        ir.attachment records, and photo.image.image (attachment=True)
        stores its own copy of the bytes on write. Left alone, this doubles
        storage and leaves the original attachments orphaned once the
        wizard closes. We delete each original attachment once its data has
        been copied into the new photo.image record.
        """
        self.ensure_one()
        Image = self.env['photo.image']
        for attachment in self.attachment_ids:
            Image.create({
                'session_id': self.session_id.id,
                'name': attachment.name,
                'image': attachment.datas,
            })
            attachment.unlink()
        return {'type': 'ir.actions.act_window_close'}