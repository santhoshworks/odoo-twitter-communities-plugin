/** @odoo-module **/

import { registry } from "@web/core/registry";
import { KanbanRecord } from "@web/views/kanban/kanban_record";
import { patch } from "@web/core/utils/patch";

/**
 * Extend the Social Post Kanban Record to show community indicator.
 */
patch(KanbanRecord.prototype, {
    /**
     * @override
     */
    setup() {
        super.setup();
    },

    /**
     * Check if this post is targeted to a Twitter Community.
     * @returns {Boolean}
     */
    get isTwitterCommunityPost() {
        const record = this.props.record;
        return record.data.post_to_community || false;
    },

    /**
     * Get the community name for display.
     * @returns {String}
     */
    get twitterCommunityName() {
        const record = this.props.record;
        if (record.data.twitter_community_id) {
            return record.data.twitter_community_id[1] || 'Community';
        }
        return '';
    },
});
