# Odoo Twitter/X Communities Plugin

Post to Twitter/X Communities directly from Odoo Social Marketing.

## Overview

This plugin extends Odoo's native Social Marketing module to support posting to Twitter/X Communities - a feature not available in the standard Odoo distribution.

## Features

- **Community Selection**: Choose which Twitter Community to post to
- **Community Discovery**: Automatically fetch and display communities you're a member of
- **Seamless Integration**: Works with existing Odoo Social Marketing workflow
- **No Extra API Costs**: Uses Odoo's existing Twitter connection

## Requirements

- Odoo 16.0+ (Enterprise or Community with Social Marketing)
- Twitter/X account connected to Odoo Social Marketing
- Membership in at least one Twitter Community

## Installation

1. Download the module from Odoo App Store
2. Place in your Odoo addons directory
3. Update app list: Settings → Apps → Update Apps List
4. Install "Social Twitter Communities"

## Configuration

1. Go to Social Marketing → Configuration → Social Accounts
2. Ensure your Twitter/X account is connected
3. The plugin will automatically fetch your communities

## Usage

1. Create a new Social Post
2. Select your Twitter/X account
3. Choose a Community from the dropdown (or leave empty for main feed)
4. Write your post and schedule/publish

## Technical Details

See `docs/TECHNICAL_IMPLEMENTATION.md` for detailed technical documentation.

## Pricing

Available on Odoo App Store for €99 (one-time purchase)

## Support

- Email: support@thoughtmap.space
- GitHub Issues: [Report a bug](https://github.com/...)

## License

LGPL-3 (same as Odoo)

## Changelog

### v1.0.0 (Coming Soon)
- Initial release
- Community selection for posts
- Community discovery and caching
