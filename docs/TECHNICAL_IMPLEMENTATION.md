# Technical Implementation Guide: Social Twitter Communities Module

## Overview

This document provides complete technical specifications for implementing and extending the **Social Twitter Communities** Odoo module. The module enables users to post directly to Twitter/X Communities from Odoo's Social Marketing interface.

**Module Version:** 17.0.1.0.0
**License:** LGPL-3
**Price:** EUR 99.00 (Odoo App Store)

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Module Structure](#2-module-structure)
3. [Twitter/X API Specifications](#3-twitterx-api-specifications)
4. [Odoo Model Implementation](#4-odoo-model-implementation)
5. [View Customization](#5-view-customization)
6. [Security Configuration](#6-security-configuration)
7. [Authentication & OAuth](#7-authentication--oauth)
8. [Error Handling](#8-error-handling)
9. [Testing Guidelines](#9-testing-guidelines)
10. [Deployment & App Store](#10-deployment--app-store)

---

## 1. Architecture Overview

### How It Works

```
┌─────────────────────────────────────────────────────────────────┐
│                     Odoo Social Marketing                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────┐    ┌──────────────────┐    ┌────────────────┐  │
│  │ social.post │───▶│ social.post.     │───▶│ Twitter API v2 │  │
│  │             │    │ twitter          │    │ POST /2/tweets │  │
│  │ + community │    │ + community_id   │    │ + community_id │  │
│  └─────────────┘    └──────────────────┘    └────────────────┘  │
│         │                                                        │
│         ▼                                                        │
│  ┌─────────────────────────┐                                    │
│  │ social.twitter.community│◀─── Sync from Twitter API         │
│  │ (cached community list) │     GET /2/communities/search     │
│  └─────────────────────────┘                                    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Key Components

1. **social.twitter.community** - Stores cached community data
2. **social.post (extended)** - Adds community selection to posts
3. **social.post.twitter (extended)** - Handles community_id in API payload
4. **social.account (extended)** - Manages community sync per account

### Dependencies

```python
'depends': [
    'social',           # Base Social Marketing module
    'social_twitter',   # Twitter integration
]
```

---

## 2. Module Structure

```
social_twitter_communities/
├── __init__.py                          # Module imports
├── __manifest__.py                      # Module metadata & pricing
│
├── models/
│   ├── __init__.py
│   ├── social_twitter_community.py      # Community model (cache)
│   ├── social_post.py                   # Post extension + community
│   └── social_account.py                # Account extension + sync
│
├── views/
│   ├── social_post_views.xml            # Post form with community field
│   └── social_twitter_community_views.xml # Community management views
│
├── security/
│   └── ir.model.access.csv              # Access rights definition
│
├── data/
│   └── ir_cron_data.xml                 # Scheduled community sync
│
├── static/
│   ├── src/
│   │   ├── js/
│   │   │   └── social_post_kanban.js    # Kanban badge for community
│   │   └── xml/
│   │       └── social_post_kanban.xml   # Kanban template extension
│   └── description/
│       ├── icon.png                     # Module icon (128x128)
│       └── banner.png                   # App Store banner
│
├── tests/
│   ├── __init__.py
│   └── test_twitter_community.py        # Unit tests
│
├── i18n/
│   └── (translation files)
│
├── docs/
│   └── TECHNICAL_IMPLEMENTATION.md      # This document
│
└── README.md                            # User documentation
```

---

## 3. Twitter/X API Specifications

### 3.1 Community Posting Endpoint

**POST /2/tweets**

Posts a tweet to a Twitter Community.

```
Base URL: https://api.x.com/2/tweets
Method: POST
Content-Type: application/json
Authorization: Bearer {access_token}
```

#### Request Payload

```json
{
  "text": "Your post content here",
  "community_id": "1146654567674912769"
}
```

#### Complete Payload with Optional Fields

```json
{
  "text": "Your post content here",
  "community_id": "1146654567674912769",
  "media": {
    "media_ids": ["1455952740635586573"]
  },
  "poll": {
    "options": ["Option 1", "Option 2"],
    "duration_minutes": 1440
  },
  "reply_settings": "following",
  "for_super_followers_only": false
}
```

#### Success Response (200 OK)

```json
{
  "data": {
    "id": "1346889436626259968",
    "text": "Your post content here"
  }
}
```

### 3.2 Community Lookup Endpoints

**GET /2/communities/{id}** - Lookup single community

```
Base URL: https://api.x.com/2/communities/{id}
Parameters: community.fields=access,created_at,description,id,join_policy,member_count,name
```

**GET /2/communities/search** - Search communities

```
Base URL: https://api.x.com/2/communities/search
Parameters: query={search_term}
```

### 3.3 Community ID Format

- **Type:** String (64-bit Snowflake ID)
- **Example:** `"1758747817642700922"`
- **Important:** Always store and transmit as STRING, not integer
- **Reason:** 64-bit IDs exceed JavaScript's safe integer limits

### 3.4 Rate Limits

| Endpoint | Limit | Window |
|----------|-------|--------|
| POST /2/tweets | 450 requests | 15 minutes |
| GET /2/communities/* | 300 requests | 15 minutes |

**Rate Limit Headers:**
```
x-rate-limit-limit: 450
x-rate-limit-remaining: 449
x-rate-limit-reset: 1642689600  (UTC epoch seconds)
```

### 3.5 Error Codes

| Code | Meaning | Common Causes |
|------|---------|---------------|
| 400 | Bad Request | Invalid JSON, missing required fields |
| 401 | Unauthorized | Invalid/expired access token |
| 403 | Forbidden | Not a community member, insufficient scopes |
| 404 | Not Found | Invalid community_id |
| 429 | Too Many Requests | Rate limit exceeded |

---

## 4. Odoo Model Implementation

### 4.1 social.twitter.community Model

This model caches Twitter Communities locally for fast access.

```python
# models/social_twitter_community.py

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)

class SocialTwitterCommunity(models.Model):
    _name = 'social.twitter.community'
    _description = 'Twitter/X Community'
    _order = 'name'

    # Core Fields
    name = fields.Char(
        string='Community Name',
        required=True,
        help='The name of the Twitter Community'
    )
    twitter_community_id = fields.Char(
        string='Twitter Community ID',
        required=True,
        index=True,
        help='64-bit Snowflake ID from Twitter (stored as string)'
    )
    description = fields.Text(string='Description')
    member_count = fields.Integer(string='Member Count')
    is_public = fields.Boolean(string='Public Community', default=True)

    # Relations
    social_account_id = fields.Many2one(
        'social.account',
        string='Twitter Account',
        required=True,
        ondelete='cascade'
    )

    # Metadata
    last_synced = fields.Datetime(string='Last Synced')
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('unique_community_per_account',
         'UNIQUE(twitter_community_id, social_account_id)',
         'This community is already linked to this Twitter account.')
    ]

    @api.model
    def sync_communities_for_account(self, social_account):
        """Fetch and sync communities from Twitter API."""
        if social_account.media_type != 'twitter':
            return self.browse()

        # Fetch from Twitter API
        communities_data = self._fetch_twitter_communities(social_account)

        synced = self.browse()
        for data in communities_data:
            existing = self.search([
                ('twitter_community_id', '=', data['id']),
                ('social_account_id', '=', social_account.id)
            ], limit=1)

            vals = {
                'name': data.get('name', 'Unknown'),
                'twitter_community_id': data['id'],
                'description': data.get('description', ''),
                'member_count': data.get('member_count', 0),
                'is_public': data.get('access', 'public') == 'public',
                'social_account_id': social_account.id,
                'last_synced': fields.Datetime.now(),
            }

            if existing:
                existing.write(vals)
                synced |= existing
            else:
                synced |= self.create(vals)

        return synced

    def _fetch_twitter_communities(self, social_account):
        """
        Make actual Twitter API call.

        Endpoint: GET /2/communities/search
        Requires: OAuth 2.0 User Context
        """
        import requests

        access_token = social_account.twitter_access_token
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }

        # Note: Twitter doesn't have a direct "get my communities" endpoint
        # Use search with user context as workaround
        url = 'https://api.x.com/2/communities/search'
        params = {
            'query': '*',  # Search all
            'community.fields': 'id,name,description,member_count,access'
        }

        try:
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            return data.get('data', [])
        except requests.RequestException as e:
            _logger.error('Twitter API error: %s', str(e))
            return []

    @api.model
    def cron_sync_all_communities(self):
        """Scheduled job to sync communities daily."""
        accounts = self.env['social.account'].search([
            ('media_type', '=', 'twitter'),
            ('is_active', '=', True)
        ])
        for account in accounts:
            self.sync_communities_for_account(account)
```

### 4.2 social.post Extension

Adds community selection to the post model.

```python
# models/social_post.py

from odoo import models, fields, api

class SocialPostTwitterCommunity(models.Model):
    _inherit = 'social.post'

    twitter_community_id = fields.Many2one(
        'social.twitter.community',
        string='Twitter Community',
        help='Select a community to post to. Leave empty for main feed.',
        domain="[('social_account_id', 'in', account_ids)]"
    )
    post_to_community = fields.Boolean(
        compute='_compute_post_to_community',
        store=True
    )

    @api.depends('twitter_community_id')
    def _compute_post_to_community(self):
        for post in self:
            post.post_to_community = bool(post.twitter_community_id)

    @api.onchange('account_ids')
    def _onchange_account_ids_community(self):
        """Clear community if account is removed."""
        if self.twitter_community_id:
            if self.twitter_community_id.social_account_id not in self.account_ids:
                self.twitter_community_id = False

    def _get_twitter_post_payload(self):
        """Add community_id to Twitter API payload."""
        payload = super()._get_twitter_post_payload()

        if self.twitter_community_id:
            payload['community_id'] = self.twitter_community_id.twitter_community_id

        return payload
```

### 4.3 social.account Extension

Adds community management to Twitter accounts.

```python
# models/social_account.py

from odoo import models, fields, api

class SocialAccountTwitterCommunity(models.Model):
    _inherit = 'social.account'

    twitter_community_ids = fields.One2many(
        'social.twitter.community',
        'social_account_id',
        string='Twitter Communities'
    )
    twitter_community_count = fields.Integer(
        compute='_compute_community_count',
        string='Community Count'
    )
    last_community_sync = fields.Datetime(string='Last Community Sync')

    @api.depends('twitter_community_ids')
    def _compute_community_count(self):
        for account in self:
            account.twitter_community_count = len(account.twitter_community_ids)

    def action_sync_twitter_communities(self):
        """Button action to manually sync communities."""
        self.ensure_one()
        if self.media_type != 'twitter':
            raise UserError('This action is only available for Twitter accounts.')

        communities = self.env['social.twitter.community'].sync_communities_for_account(self)
        self.last_community_sync = fields.Datetime.now()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': f'Synced {len(communities)} communities',
                'type': 'success',
            }
        }

    def action_view_twitter_communities(self):
        """Button to open community list view."""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Twitter Communities',
            'res_model': 'social.twitter.community',
            'view_mode': 'tree,form',
            'domain': [('social_account_id', '=', self.id)],
            'context': {'default_social_account_id': self.id},
        }
```

---

## 5. View Customization

### 5.1 Post Form View Extension

```xml
<!-- views/social_post_views.xml -->
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="social_post_view_form_community" model="ir.ui.view">
        <field name="name">social.post.form.community</field>
        <field name="model">social.post</field>
        <field name="inherit_id" ref="social.social_post_view_form"/>
        <field name="arch" type="xml">
            <!-- Add community field after account selection -->
            <xpath expr="//field[@name='account_ids']" position="after">
                <field name="twitter_community_id"
                       placeholder="Post to main feed"
                       options="{'no_create': True, 'no_open': True}"
                       attrs="{'invisible': [('has_twitter_accounts', '=', False)]}"/>
            </xpath>
        </field>
    </record>

    <!-- Add filter for community posts -->
    <record id="social_post_view_search_community" model="ir.ui.view">
        <field name="name">social.post.search.community</field>
        <field name="model">social.post</field>
        <field name="inherit_id" ref="social.social_post_view_search"/>
        <field name="arch" type="xml">
            <xpath expr="//search" position="inside">
                <filter name="community_posts"
                        string="Community Posts"
                        domain="[('post_to_community', '=', True)]"/>
                <filter name="main_feed_posts"
                        string="Main Feed Posts"
                        domain="[('post_to_community', '=', False)]"/>
            </xpath>
        </field>
    </record>
</odoo>
```

### 5.2 XPath Position Reference

| Position | Effect |
|----------|--------|
| `inside` | Insert as last child |
| `after` | Insert after element |
| `before` | Insert before element |
| `replace` | Replace entire element |
| `attributes` | Modify element attributes |

---

## 6. Security Configuration

### 6.1 Access Rights

```csv
# security/ir.model.access.csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_social_twitter_community_user,social.twitter.community.user,model_social_twitter_community,social.group_social_user,1,0,0,0
access_social_twitter_community_manager,social.twitter.community.manager,model_social_twitter_community,social.group_social_manager,1,1,1,1
```

### 6.2 Access Rights Matrix

| Group | Read | Write | Create | Delete |
|-------|------|-------|--------|--------|
| Social User | Yes | No | No | No |
| Social Manager | Yes | Yes | Yes | Yes |

---

## 7. Authentication & OAuth

### 7.1 OAuth 2.0 Scopes Required

For community posting, the following OAuth 2.0 scopes are required:

```
tweet.read tweet.write users.read offline.access
```

### 7.2 Token Storage

Odoo's `social_twitter` module stores OAuth tokens in `social.account`:

- `twitter_access_token` - OAuth 2.0 access token
- `twitter_refresh_token` - Refresh token for renewal
- `twitter_token_expiry` - Token expiration datetime

### 7.3 Token Refresh Implementation

```python
def _refresh_twitter_token(self, social_account):
    """Refresh expired OAuth 2.0 token."""
    import requests

    refresh_token = social_account.twitter_refresh_token
    client_id = self.env['ir.config_parameter'].sudo().get_param(
        'social_twitter.client_id'
    )

    response = requests.post(
        'https://api.twitter.com/2/oauth2/token',
        data={
            'grant_type': 'refresh_token',
            'refresh_token': refresh_token,
            'client_id': client_id,
        }
    )

    if response.status_code == 200:
        data = response.json()
        social_account.write({
            'twitter_access_token': data['access_token'],
            'twitter_refresh_token': data.get('refresh_token', refresh_token),
        })
```

---

## 8. Error Handling

### 8.1 Twitter API Error Handling

```python
import requests
from odoo.exceptions import UserError

def _post_to_twitter_community(self, payload):
    """Post with comprehensive error handling."""
    try:
        response = requests.post(
            'https://api.x.com/2/tweets',
            headers=self._get_twitter_headers(),
            json=payload,
            timeout=30
        )

        if response.status_code == 200:
            return response.json()['data']

        # Handle specific error codes
        if response.status_code == 401:
            raise UserError(
                'Twitter authentication failed. Please reconnect your account.'
            )
        elif response.status_code == 403:
            error_data = response.json()
            if 'not permitted' in str(error_data).lower():
                raise UserError(
                    'You are not a member of this community or lack posting permissions.'
                )
            raise UserError('Access denied. Check your Twitter permissions.')
        elif response.status_code == 404:
            raise UserError('Community not found. It may have been deleted.')
        elif response.status_code == 429:
            reset_time = response.headers.get('x-rate-limit-reset')
            raise UserError(
                f'Rate limit exceeded. Please wait and try again.'
            )
        else:
            raise UserError(f'Twitter API error: {response.text}')

    except requests.Timeout:
        raise UserError('Twitter request timed out. Please try again.')
    except requests.RequestException as e:
        raise UserError(f'Network error: {str(e)}')
```

### 8.2 Odoo Validation

```python
@api.constrains('twitter_community_id', 'account_ids')
def _check_community_account_match(self):
    for post in self:
        if post.twitter_community_id:
            if post.twitter_community_id.social_account_id not in post.account_ids:
                raise ValidationError(
                    'Selected community does not belong to any selected Twitter account.'
                )
```

---

## 9. Testing Guidelines

### 9.1 Unit Tests

```python
# tests/test_twitter_community.py

from odoo.tests import TransactionCase
from odoo.exceptions import ValidationError

class TestTwitterCommunity(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Community = cls.env['social.twitter.community']
        cls.Account = cls.env['social.account']

        # Create test account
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
        self.assertTrue(community.active)

    def test_community_unique_constraint(self):
        """Test that duplicate community_id per account raises error."""
        self.Community.create({
            'name': 'Community 1',
            'twitter_community_id': '1234567890123456789',
            'social_account_id': self.test_account.id,
        })
        with self.assertRaises(Exception):
            self.Community.create({
                'name': 'Community 2',
                'twitter_community_id': '1234567890123456789',  # Same ID
                'social_account_id': self.test_account.id,
            })

    def test_post_community_selection(self):
        """Test that post correctly links to community."""
        community = self.Community.create({
            'name': 'Test Community',
            'twitter_community_id': '1234567890123456789',
            'social_account_id': self.test_account.id,
        })

        post = self.env['social.post'].create({
            'message': 'Test post',
            'account_ids': [(4, self.test_account.id)],
            'twitter_community_id': community.id,
        })

        self.assertTrue(post.post_to_community)
        self.assertEqual(post.twitter_community_id, community)

    def test_payload_includes_community_id(self):
        """Test that Twitter payload includes community_id."""
        community = self.Community.create({
            'name': 'Test Community',
            'twitter_community_id': '9876543210987654321',
            'social_account_id': self.test_account.id,
        })

        post = self.env['social.post'].create({
            'message': 'Test post',
            'account_ids': [(4, self.test_account.id)],
            'twitter_community_id': community.id,
        })

        payload = post._get_twitter_post_payload()
        self.assertEqual(payload.get('community_id'), '9876543210987654321')
```

### 9.2 Running Tests

```bash
# Run all module tests
odoo-bin -c odoo.conf -d test_db --test-enable -i social_twitter_communities

# Run specific test class
odoo-bin -c odoo.conf -d test_db --test-tags=twitter_community

# Run with test coverage
coverage run odoo-bin -c odoo.conf -d test_db --test-enable -i social_twitter_communities
coverage report -m
```

---

## 10. Deployment & App Store

### 10.1 Odoo App Store Requirements

**Manifest Checklist:**
- [ ] Module name ≤ 25 characters
- [ ] Version follows semantic versioning (17.0.1.0.0)
- [ ] License: LGPL-3 or OPL-1
- [ ] Complete dependencies list
- [ ] Author and website specified
- [ ] Proper category assignment

**Code Quality:**
- [ ] PEP 8 compliant (4 spaces, 79-char lines)
- [ ] No obfuscated or encrypted code
- [ ] No shell commands or system calls
- [ ] Proper error handling
- [ ] Security best practices

**Required Assets:**
- [ ] `static/description/icon.png` (128x128)
- [ ] `static/description/banner.png` (1024x368)
- [ ] Screenshots showing functionality

### 10.2 Pricing Model

| Item | Amount |
|------|--------|
| App Store Price | EUR 99.00 |
| Odoo Commission | 30% (EUR 29.70) |
| Developer Revenue | 70% (EUR 69.30) |
| Payout Threshold | EUR 400 |

### 10.3 Deployment Steps

1. **Validate Module**
   ```bash
   odoo-bin scaffold social_twitter_communities ./addons
   odoo-bin -c odoo.conf -i social_twitter_communities --test-enable
   ```

2. **Create ZIP Package**
   ```bash
   cd /path/to/addons
   zip -r social_twitter_communities-17.0.1.0.0.zip social_twitter_communities/
   ```

3. **Submit to App Store**
   - Go to https://apps.odoo.com/apps/vendor
   - Upload ZIP file
   - Fill in marketing description
   - Add screenshots
   - Set price and submit for review

---

## Implementation Checklist

```
Phase 1: Core Development
☐ Create module structure
☐ Implement social.twitter.community model
☐ Extend social.post with community field
☐ Extend social.account with sync functionality
☐ Create view XML files
☐ Configure security access rights

Phase 2: Twitter API Integration
☐ Implement community search/lookup
☐ Add community_id to posting payload
☐ Handle OAuth token refresh
☐ Implement rate limit handling
☐ Add comprehensive error handling

Phase 3: Testing
☐ Write unit tests
☐ Test with real Twitter account
☐ Test error scenarios
☐ Performance testing

Phase 4: Documentation & Polish
☐ Write user documentation
☐ Create App Store assets
☐ Add translations (i18n)
☐ Final code review

Phase 5: Deployment
☐ Package for App Store
☐ Submit for review
☐ Address review feedback
☐ Publish and market
```

---

## References

### Twitter/X API Documentation
- [POST /2/tweets](https://developer.x.com/en/docs/x-api/tweets/manage-tweets/api-reference/post-tweets)
- [Communities Lookup](https://docs.x.com/x-api/communities/lookup/introduction)
- [OAuth 2.0 Authentication](https://docs.x.com/fundamentals/authentication/oauth-2-0/overview)
- [Rate Limits](https://docs.x.com/x-api/fundamentals/rate-limits)

### Odoo Documentation
- [Module Manifests](https://www.odoo.com/documentation/17.0/developer/reference/backend/module.html)
- [ORM API](https://www.odoo.com/documentation/17.0/developer/reference/backend/orm.html)
- [Views](https://www.odoo.com/documentation/17.0/developer/reference/backend/views.html)
- [Security](https://www.odoo.com/documentation/17.0/developer/reference/backend/security.html)
- [App Store Guidelines](https://apps.odoo.com/apps/vendor-guidelines)

---

*Document Version: 1.0.0*
*Last Updated: February 2026*
*Author: ThoughtMap Technologies*
