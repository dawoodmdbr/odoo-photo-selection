from odoo import http, _
from odoo.exceptions import AccessError, UserError
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal

class PhotoSelectionPortal(CustomerPortal):
    
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        values['session_count'] = request.env['photo.session'].search_count([])
        return values
    
    @http.route(['/my/photo-sessions'], types='http', auth='user', website=True)
    def portal_my_photo_sessions(self, **kw):
        sessions = request.env['photo.session'].search([])
        return request.render('photo_selection.portal_my_photo_sessions', {
            'sessions': sessions,
        })
        
    @http.route(['/my/photo-sessions/<int:session_id>'], types='http', auth='user', website=True)
    def portal_photo_session_gallery(self, session_id, **kw):
        # Security review §6: a record that exists but isn't visible to this
        # portal user (blocked by ir.rule) must 404 exactly like a record
        # that doesn't exist at all, with no unhandled AccessError reaching
        # a 500 page and no signal that leaks whether the ID is real.
        if not request.env['photo.session'].sudo().browse(session_id).exists():
            return request.not_found()
        try:
            session = request.env['photo.session'].browse(session_id)
            # Force access check now (name is read by the template anyway).
            session.name
        except AccessError:
            return request.not_found()
        return request.render('photo_selection.portal_photo_session_gallery',{
            'session': session,
        })
        
    @http.route(['/my/photo-sessions/submit'], types='http', auth='user', website=True, methods=['POST'], csrf=True)
    def portal_submit_photo_selection(self, **post):
        session_id = int(post.get('session_id', 0))

        if not request.env['photo.session'].sudo().browse(session_id).exists():
            return request.not_found()
        try:
            session = request.env['photo.session'].browse(session_id)
            session.name
        except AccessError:
            return request.not_found()

        # Security review §7: validate state before any field writes, rather
        # than relying on action_submit_selection() to catch it after the
        # photo.image records have already been mutated.
        if session.state != 'under_review':
            return request.redirect(f'/my/photo-sessions/{session.id}')

        print_ids = []
        photobook_ids = []
        for image in session.image_ids:
            if post.get(f'print_{image.id}'):
                print_ids.append(image.id)
            if post.get(f'photobook_{image.id}'):
                photobook_ids.append(image.id)
            image.sudo().write({
                'marked_for_print': bool(post.get(f'print_{image.id}')),
                'marked_for_photobook': bool(post.get(f'photobook_{image.id}')),
            })

        try:
            session.action_submit_selection(print_ids, photobook_ids)
        except UserError:
            # Stale/duplicate submission (e.g. double-click, or state
            # changed since the page loaded) - send the client back to the
            # gallery instead of Odoo's generic error page.
            return request.redirect(f'/my/photo-sessions/{session.id}')

        return request.redirect(f'/my/photo-sessions/{session.id}')