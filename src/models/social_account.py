# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class SocialAccountTwitterCommunity(models.Model):
    """
    Extend social.account to add community management for Twitter accounts.
    """
    _inherit = 'social.account'

    twitter_community_ids = fields.One2many(
        'social.twitter.community',
        'social_account_id',
        string='Twitter Communities',
        help='Twitter Communities this account is a member of'
    )
    twitter_community_count = fields.Integer(
        string='Community Count',
        compute='_compute_twitter_community_count'
    )
    last_community_sync = fields.Datetime(
        string='Last Community Sync',
        help='When communities were last synced from Twitter'
    )

    @api.depends('twitter_community_ids')
    def _compute_twitter_community_count(self):
        for account in self:
            account.twitter_community_count = len(account.twitter_community_ids)

    def action_sync_twitter_communities(self):
        """
        Button action to manually sync Twitter communities.
        """
        self.ensure_one()

        if self.media_type != 'twitter':
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Not a Twitter Account',
                    'message': 'Community sync is only available for Twitter accounts.',
                    'type': 'warning',
                }
            }

        Community = self.env['social.twitter.community']
        synced = Community.sync_communities_for_account(self)

        self.last_community_sync = fields.Datetime.now()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Communities Synced',
                'message': f'Successfully synced {len(synced)} communities.',
                'type': 'success',
            }
        }

    def action_view_twitter_communities(self):
        """
        Button action to view Twitter communities for this account.
        """
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': f'Communities - {self.name}',
            'res_model': 'social.twitter.community',
            'view_mode': 'tree,form',
            'domain': [('social_account_id', '=', self.id)],
            'context': {'default_social_account_id': self.id},
        }
