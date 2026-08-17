# type: ignore
{
    'name': 'Photo Selection & Print Ordering',
    'version': '19.0.1.0.1',
    'summary': 'Client photo selection portal with automatic sales order generation',
    'description': """
Photo Selection & Print/Photobook Ordering
===========================================
Allows a photographer to upload client session photos, lets clients
select favorites through the Odoo portal, and generates a sales
order from the finalized selection.
    """,
    'category': 'Sales',
    'author': 'Your Name Here',
    'website': 'https://example.com',
    'license': 'LGPL-3',
    'depends': ['base', 'portal', 'sale'],
    'data': [
        'security/ir.model.access.csv',
        'security/photo_selection_security.xml',
        'data/product_data.xml',
        'wizard/photo_image_upload_wizard_views.xml',
        'views/photo_session_views.xml',
        'views/photo_image_views.xml',
        'templates/portal_gallery_templates.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}