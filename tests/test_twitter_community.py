# -*- coding: utf-8 -*-

from odoo.tests import TransactionCase
from odoo.exceptions import ValidationError
from unittest.mock import patch, MagicMock


class TestTwitterCommunity(TransactionCase):
    """Test cases for social.twitter.community model."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Community = cls.env['social.twitter.community']
        cls.Account = cls.env['social.account']
        cls.Post = cls.env['social.post']

        # Create test social account
        cls.test_account = cls.Account.create({
            'name': 'Test Twitter Account',
            'media_type': 'twitter',
        })

    def test_community_creation(self):
        """Test creating a Twitter community record."""
        community = self.Community.create({
            'name': 'Test Community',
            'twitter_community_id': '1234567890123456789',
            'social_account_id': self.test_account.id,
        })

        self.assertEqual(community.name, 'Test Community')
        self.assertEqual(community.twitter_community_id, '1234567890123456789')
        self.assertTrue(community.active)
        self.assertTrue(community.is_public)

    def test_community_unique_constraint(self):
        """Test that duplicate community_id per account raises error."""
        self.Community.create({
            'name': 'Community 1',
            'twitter_community_id': '1111111111111111111',
            'social_account_id': self.test_account.id,
        })

        with self.assertRaises(Exception):
            self.Community.create({
                'name': 'Community 2',
                'twitter_community_id': '1111111111111111111',  # Same ID
                'social_account_id': self.test_account.id,
            })

    def test_community_different_accounts(self):
        """Test that same community_id can exist for different accounts."""
        second_account = self.Account.create({
            'name': 'Second Twitter Account',
            'media_type': 'twitter',
        })

        # Create community for first account
        self.Community.create({
            'name': 'Shared Community',
            'twitter_community_id': '2222222222222222222',
            'social_account_id': self.test_account.id,
        })

        # Same community_id for different account should work
        community2 = self.Community.create({
            'name': 'Shared Community',
            'twitter_community_id': '2222222222222222222',
            'social_account_id': second_account.id,
        })

        self.assertTrue(community2.id)

    def test_community_cascade_delete(self):
        """Test that communities are deleted when account is deleted."""
        account = self.Account.create({
            'name': 'Temporary Account',
            'media_type': 'twitter',
        })

        community = self.Community.create({
            'name': 'Temp Community',
            'twitter_community_id': '3333333333333333333',
            'social_account_id': account.id,
        })

        community_id = community.id
        account.unlink()

        # Community should be deleted
        self.assertFalse(self.Community.browse(community_id).exists())


class TestSocialPostCommunity(TransactionCase):
    """Test cases for social.post community extension."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Community = cls.env['social.twitter.community']
        cls.Account = cls.env['social.account']
        cls.Post = cls.env['social.post']

        # Create test account
        cls.test_account = cls.Account.create({
            'name': 'Test Twitter Account',
            'media_type': 'twitter',
        })

        # Create test community
        cls.test_community = cls.Community.create({
            'name': 'Test Community',
            'twitter_community_id': '9876543210987654321',
            'social_account_id': cls.test_account.id,
        })

    def test_post_with_community(self):
        """Test creating a post with community selection."""
        post = self.Post.create({
            'message': 'Test post to community',
            'account_ids': [(4, self.test_account.id)],
            'twitter_community_id': self.test_community.id,
        })

        self.assertTrue(post.post_to_community)
        self.assertEqual(post.twitter_community_id, self.test_community)

    def test_post_without_community(self):
        """Test that post_to_community is False when no community selected."""
        post = self.Post.create({
            'message': 'Test post to main feed',
            'account_ids': [(4, self.test_account.id)],
        })

        self.assertFalse(post.post_to_community)
        self.assertFalse(post.twitter_community_id)

    def test_post_payload_includes_community_id(self):
        """Test that Twitter payload includes community_id when set."""
        post = self.Post.create({
            'message': 'Test post',
            'account_ids': [(4, self.test_account.id)],
            'twitter_community_id': self.test_community.id,
        })

        # Mock the parent method to avoid actual API calls
        with patch.object(type(post), '_get_twitter_post_payload',
                         return_value={'text': 'Test post'}):
            # Call the method directly
            payload = post._get_twitter_post_payload()

        # The community_id should be added in the overridden method
        self.assertIn('community_id', payload)
        self.assertEqual(payload['community_id'], '9876543210987654321')

    def test_community_cleared_on_account_removal(self):
        """Test that community is cleared when account is removed from post."""
        post = self.Post.create({
            'message': 'Test post',
            'account_ids': [(4, self.test_account.id)],
            'twitter_community_id': self.test_community.id,
        })

        # Simulate removing the account
        post.account_ids = [(5, 0, 0)]  # Clear all accounts
        post._onchange_account_ids_community()

        self.assertFalse(post.twitter_community_id)


class TestSocialAccountCommunity(TransactionCase):
    """Test cases for social.account community extension."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Community = cls.env['social.twitter.community']
        cls.Account = cls.env['social.account']

    def test_community_count(self):
        """Test community count computed field."""
        account = self.Account.create({
            'name': 'Test Account',
            'media_type': 'twitter',
        })

        self.assertEqual(account.twitter_community_count, 0)

        # Create communities
        self.Community.create({
            'name': 'Community 1',
            'twitter_community_id': '1111111111111111111',
            'social_account_id': account.id,
        })
        self.Community.create({
            'name': 'Community 2',
            'twitter_community_id': '2222222222222222222',
            'social_account_id': account.id,
        })

        # Refresh the record
        account.invalidate_recordset()
        self.assertEqual(account.twitter_community_count, 2)

    def test_sync_action_non_twitter(self):
        """Test that sync action shows warning for non-Twitter accounts."""
        account = self.Account.create({
            'name': 'Facebook Account',
            'media_type': 'facebook',
        })

        result = account.action_sync_twitter_communities()

        self.assertEqual(result['type'], 'ir.actions.client')
        self.assertEqual(result['params']['type'], 'warning')

    def test_view_communities_action(self):
        """Test view communities action returns correct window action."""
        account = self.Account.create({
            'name': 'Test Account',
            'media_type': 'twitter',
        })

        result = account.action_view_twitter_communities()

        self.assertEqual(result['type'], 'ir.actions.act_window')
        self.assertEqual(result['res_model'], 'social.twitter.community')
        self.assertIn(('social_account_id', '=', account.id), result['domain'])
