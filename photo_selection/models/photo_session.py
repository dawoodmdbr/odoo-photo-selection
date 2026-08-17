from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PhotoSession(models.Model):
    _name = 'photo.session'
    _description = 'Photo Session'
    # Security review §5: portal.mixin removed. Access is already fully
    # secured via auth='user' on the portal routes plus the ir.rule domain
    # restricting portal users to their own sessions; nothing in this module
    # references access_token/access_url, so the mixin was dead weight.
    _order = 'session_date desc, name'
    
    name = fields.Char(string='Reference', required=True)
    partner_id = fields.Many2one('res.partner', string='Client', required=True)
    session_date = fields.Date(string='Session Date')
    
    state = fields.Selection(
        [
            ('uploaded', 'Uploaded'),
            ('under_review', 'Under Client Review'),
            ('submitted', 'Selection Submitted'),
            ('confirmed', 'Order Confirmed'),
            ('fulfilled', 'Fulfilled')
        ],
        string='Status',
        default='uploaded',
        required=True
    )
    
    image_ids = fields.One2many('photo.image', 'session_id', string='Photos')
    selection_ids = fields.One2many('photo.selection', 'session_id', string='Selections')
    sale_order_id = fields.Many2one('sale.order', string='Sale Order', compute='_compute_sale_order_id', store=True)

    @api.depends('selection_ids.sale_order_id')
    def _compute_sale_order_id(self):
        for session in self:
            finalized = session.selection_ids.filtered(lambda s: s.sale_order_id)
            session.sale_order_id = finalized[:1].sale_order_id
    
    currency_id = fields.Many2one(
        'res.currency', string='Currency',
        related='company_id.currency_id', store=True, readonly=True,
    )
    company_id = fields.Many2one(
        'res.company', string='Company',
        default=lambda self: self.env.company,
    )
    print_price = fields.Monetary(string='Print Price (per photo)', currency_field='currency_id')
    photobook_price = fields.Monetary(string='Photobook Price (per photo)', currency_field='currency_id')
    
    notes = fields.Text(string='Notes')
    
    def action_submit_selection(self, print_image_ids, photobook_image_ids):
        self.ensure_one()

        if self.state != 'under_review':
            raise UserError(_('This session is not open for selection submission.'))

        if not print_image_ids and not photobook_image_ids:
            raise UserError(_('Please select at least one photo before submitting.'))

        selection = self.env['photo.selection'].sudo().create({
            'session_id': self.id,
            'print_photo_ids': [(6, 0, print_image_ids)],
            'photobook_photo_ids': [(6, 0, photobook_image_ids)],
            'state': 'submitted',
            'submitted_at': fields.Datetime.now(),
        })

        self.sudo().write({'state': 'submitted'})

        return selection

    def action_finalize_selection(self):
        self.ensure_one()

        if self.state != 'submitted':
            raise UserError(_('Only sessions with a submitted selection can be finalized.'))

        selection = self.selection_ids.filtered(lambda s: s.state == 'submitted')
        if not selection:
            raise UserError(_('No submitted selection found for this session.'))

        selection.ensure_one()

        selection.write({
            'state': 'finalized',
            'finalized_at': fields.Datetime.now(),
        })

        selection._generate_sale_order()
    
    def action_start_review(self):
        self.ensure_one()
        if self.state != 'uploaded':
            raise UserError(_('Only sessions in Uploaded status can be moved to Under Client Review.'))
        self.write({'state': 'under_review'})

    def _on_sale_order_confirmed(self):
        for session in self:
            if session.state == 'submitted':
                session.sudo().write({'state': 'confirmed'})

    def action_mark_fulfilled(self):
        self.ensure_one()
        if self.state != 'confirmed':
            raise UserError(_('Only sessions with a confirmed order can be marked as Fulfilled.'))
        self.write({'state': 'fulfilled'})

    def action_view_sale_order(self):
        """Open the exact sale order linked to this session (item 4).

        Replaces the previous smart button, which pointed at the general
        orders list with a search filter instead of the specific record.
        """
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Sale Order'),
            'res_model': 'sale.order',
            'view_mode': 'form',
            'res_id': self.sale_order_id.id,
        }