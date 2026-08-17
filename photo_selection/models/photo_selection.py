from odoo import models, fields, _


class PhotoSelection(models.Model):
    _name = 'photo.selection'
    _description = 'Photo Selection'
    _order = 'submitted_at desc'

    session_id = fields.Many2one('photo.session', string='Session', required=True, ondelete='cascade')
    sale_order_id = fields.Many2one('sale.order', string='Sale Order')

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('finalized', 'Finalized'),
        ],
        string='Status',
        default='draft',
        required=True,
    )

    submitted_at = fields.Datetime(string='Submitted At')
    finalized_at = fields.Datetime(string='Finalized At')

    print_photo_ids = fields.Many2many(
        'photo.image',
        'photo_selection_print_rel',
        'selection_id',
        'photo_id',
        string='Photos for Print',
    )
    photobook_photo_ids = fields.Many2many(
        'photo.image',
        'photo_selection_photobook_rel',
        'selection_id',
        'photo_id',
        string='Photos for Photobook',
    )

    def _generate_sale_order(self):
        self.ensure_one()

        if self.sale_order_id:
            return self.sale_order_id

        order_lines = []

        print_count = len(self.print_photo_ids)
        if print_count:
            print_product = self.env.ref('photo_selection.product_photo_print')
            order_lines.append((0, 0, {
                'product_id': print_product.id,
                'name': _('%(product)s — %(session)s (%(count)s photos)', product=print_product.name,
                          session=self.session_id.name, count=print_count),
                'product_uom_qty': print_count,
                'price_unit': self.session_id.print_price,
            }))

        photobook_count = len(self.photobook_photo_ids)
        if photobook_count:
            photobook_product = self.env.ref('photo_selection.product_photo_photobook')
            order_lines.append((0, 0, {
                'product_id': photobook_product.id,
                'name': _('%(product)s — %(session)s (%(count)s photos)', product=photobook_product.name,
                          session=self.session_id.name, count=photobook_count),
                'product_uom_qty': photobook_count,
                'price_unit': self.session_id.photobook_price,
            }))

        order = self.env['sale.order'].sudo().create({
            'partner_id': self.session_id.partner_id.id,
            'order_line': order_lines,
        })

        self.sudo().write({'sale_order_id': order.id})

        return order