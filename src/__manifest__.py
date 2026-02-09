# -*- coding: utf-8 -*-
{
    'name': 'Social Twitter Communities',
    'version': '17.0.1.0.0',
    'category': 'Marketing/Social Marketing',
    'summary': 'Post to Twitter/X Communities from Odoo Social Marketing',
    'description': """
Social Twitter Communities
==========================

Extend Odoo Social Marketing to support posting to Twitter/X Communities.

Features:
---------
* Select Twitter Communities when creating social posts
* Automatic community discovery and caching
* Seamless integration with existing Social Marketing workflow
* No additional API costs - uses existing Odoo Twitter connection

Requirements:
-------------
* Odoo 16.0+ with Social Marketing module
* Twitter/X account connected to Odoo
* Membership in at least one Twitter Community

Usage:
------
1. Connect your Twitter account in Social Marketing
2. Create a new Social Post
3. Select a Community from the dropdown
4. Publish or schedule your post

The post will be published to the selected Twitter Community instead of your main feed.
    """,
    'author': 'ThoughtMap Technologies',
    'website': 'https://thoughtmap.space',
    'license': 'LGPL-3',
    'depends': [
        'social',
        'social_twitter',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/social_post_views.xml',
        'views/social_twitter_community_views.xml',
        'data/ir_cron_data.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'social_twitter_communities/static/src/js/social_post_kanban.js',
            'social_twitter_communities/static/src/xml/social_post_kanban.xml',
        ],
    },
    'images': [
        'static/description/banner.png',
        'static/description/icon.png',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,

    # Odoo App Store pricing
    'price': 99.00,
    'currency': 'EUR',
}
