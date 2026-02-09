# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class SocialTwitterCommunity(models.Model):
    """
    Model to store Twitter/X Communities that the user is a member of.
    Communities are fetched from Twitter API and cached locally.
    """
    _name = 'social.twitter.community'
    _description = 'Twitter/X Community'
    _order = 'name'

    name = fields.Char(
        string='Community Name',
        required=True,
        help='The name of the Twitter Community'
    )
    twitter_community_id = fields.Char(
        string='Twitter Community ID',
        required=True,
        index=True,
        help='The unique identifier of the community on Twitter/X'
    )
    description = fields.Text(
        string='Description',
        help='Community description from Twitter'
    )
    member_count = fields.Integer(
        string='Member Count',
        help='Number of members in the community'
    )
    is_public = fields.Boolean(
        string='Public Community',
        default=True,
        help='Whether the community is public or private'
    )
    social_account_id = fields.Many2one(
        'social.account',
        string='Twitter Account',
        required=True,
        ondelete='cascade',
        help='The Twitter account this community belongs to'
    )
    last_synced = fields.Datetime(
        string='Last Synced',
        help='When the community data was last fetched from Twitter'
    )
    active = fields.Boolean(
        string='Active',
        default=True
    )

    _sql_constraints = [
        ('unique_community_per_account',
         'UNIQUE(twitter_community_id, social_account_id)',
         'This community is already linked to this Twitter account.')
    ]

    @api.model
    def sync_communities_for_account(self, social_account):
        """
        Fetch and sync communities from Twitter for a given social account.

        Args:
            social_account: social.account record for Twitter

        Returns:
            List of social.twitter.community records
        """
        if social_account.media_type != 'twitter':
            return self.browse()

        try:
            # Call Twitter API to get user's communities
            communities_data = self._fetch_twitter_communities(social_account)

            synced_communities = self.browse()
            for community_data in communities_data:
                community = self.search([
                    ('twitter_community_id', '=', community_data['id']),
                    ('social_account_id', '=', social_account.id)
                ], limit=1)

                vals = {
                    'name': community_data.get('name', 'Unknown Community'),
                    'twitter_community_id': community_data['id'],
                    'description': community_data.get('description', ''),
                    'member_count': community_data.get('member_count', 0),
                    'is_public': community_data.get('is_public', True),
                    'social_account_id': social_account.id,
                    'last_synced': fields.Datetime.now(),
                }

                if community:
                    community.write(vals)
                else:
                    community = self.create(vals)

                synced_communities |= community

            _logger.info(
                'Synced %d communities for Twitter account %s',
                len(synced_communities), social_account.name
            )
            return synced_communities

        except Exception as e:
            _logger.error(
                'Failed to sync Twitter communities for account %s: %s',
                social_account.name, str(e)
            )
            return self.browse()

    def _fetch_twitter_communities(self, social_account):
        """
        Fetch communities from Twitter API.

        This method makes the actual API call to Twitter to get
        the list of communities the user is a member of.

        Args:
            social_account: social.account record

        Returns:
            List of community data dictionaries
        """
        # TODO: Implement actual Twitter API call
        # The Twitter API endpoint for communities is:
        # GET /2/users/:id/communities
        #
        # This requires the social_twitter module's OAuth tokens
        # which are stored in the social.account record
        #
        # For now, return empty list - implement when API details are confirmed

        _logger.warning(
            'Twitter Communities API call not yet implemented for account %s',
            social_account.name
        )
        return []

    @api.model
    def cron_sync_all_communities(self):
        """
        Cron job to periodically sync communities for all Twitter accounts.
        """
        twitter_accounts = self.env['social.account'].search([
            ('media_type', '=', 'twitter'),
            ('is_active', '=', True)
        ])

        for account in twitter_accounts:
            self.sync_communities_for_account(account)

        _logger.info('Completed community sync for %d Twitter accounts', len(twitter_accounts))
