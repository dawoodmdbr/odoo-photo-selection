from odoo import models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def action_confirm(self):
        result = super().action_confirm()
        for order in self:
            sessions = self.env['photo.session'].search([('sale_order_id', '=', order.id)])
            sessions._on_sale_order_confirmed()
        return result