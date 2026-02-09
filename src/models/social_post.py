# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)


class SocialPostTwitterCommunity(models.Model):
    """
    Extend social.post to add Twitter Community selection.
    """
    _inherit = 'social.post'

    twitter_community_id = fields.Many2one(
        'social.twitter.community',
        string='Twitter Community',
        help='Select a Twitter Community to post to. Leave empty to post to main feed.',
        domain="[('social_account_id', 'in', account_ids)]"
    )
    post_to_community = fields.Boolean(
        string='Post to Community',
        compute='_compute_post_to_community',
        store=True,
        help='Whether this post will be published to a Twitter Community'
    )

    @api.depends('twitter_community_id')
    def _compute_post_to_community(self):
        for post in self:
            post.post_to_community = bool(post.twitter_community_id)

    @api.onchange('account_ids')
    def _onchange_account_ids_community(self):
        """
        Clear community selection if the associated Twitter account is removed.
        """
        if self.twitter_community_id:
            if self.twitter_community_id.social_account_id not in self.account_ids:
                self.twitter_community_id = False

    def _get_twitter_post_payload(self):
        """
        Override to add community_id to Twitter post payload.

        This method is called by the social_twitter module when
        creating the API request to Twitter.
        """
        payload = super()._get_twitter_post_payload()

        if self.twitter_community_id:
            # Add community_id to the tweet creation payload
            # Twitter API v2 POST /2/tweets accepts community_id parameter
            payload['community_id'] = self.twitter_community_id.twitter_community_id
            _logger.info(
                'Adding community_id %s to Twitter post %s',
                self.twitter_community_id.twitter_community_id,
                self.id
            )

        return payload


class SocialPostTwitter(models.Model):
    """
    Extend social.post.twitter to handle community posting.

    This model handles the actual Twitter-specific post data
    and API interactions.
    """
    _inherit = 'social.post.twitter'

    community_id = fields.Char(
        string='Community ID',
        help='Twitter Community ID for this post'
    )

    def _prepare_post_values(self):
        """
        Prepare values for Twitter API post creation.
        """
        values = super()._prepare_post_values()

        # Check if parent social.post has a community selected
        if self.social_post_id.twitter_community_id:
            values['community_id'] = (
                self.social_post_id.twitter_community_id.twitter_community_id
            )

        return values

    def _post_to_twitter(self):
        """
        Override the Twitter posting method to include community_id.

        This is the core method that sends the post to Twitter.
        We need to modify the API payload to include the community_id
        when posting to a community.
        """
        # Get the base implementation
        result = super()._post_to_twitter()

        # Log community posting for debugging
        if self.community_id:
            _logger.info(
                'Posted to Twitter Community %s: %s',
                self.community_id,
                self.message[:50] if self.message else 'No message'
            )

        return result
