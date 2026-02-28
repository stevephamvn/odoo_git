/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

/**
 * Enterprise-style dashboard for quick access to HR.
 * Load cards từ database (có thể cấu hình trên web)
 */

const SECTIONS = [
    { key: "hr", title: "Nhân sự" },
    { key: "payroll", title: "Tiền lương" },
    { key: "tools", title: "Công cụ" },
];

export class HRPayrollQuickAccessDashboard extends Component {
    static template = "hr_payroll_quick_access.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.allCards = [];

        this.state = useState({
            query: "",
            loading: true,
        });

        onWillStart(async () => {
            await this._loadCards();
        });
    }

    async _loadCards() {
        try {
            // Load cards từ database
            const cards = await this.orm.call("hr.dashboard.card", "get_dashboard_cards", []);
            this.allCards = cards;
            this.state.loading = false;
        } catch (error) {
            console.error("Error loading dashboard cards:", error);
            this.notification.add(
                "Không thể tải cấu hình dashboard. Vui lòng thử lại.",
                { type: "warning" }
            );
            this.state.loading = false;
        }
    }

    get sections() {
        const q = (this.state.query || "").trim().toLowerCase();
        const cards = this.allCards.filter((c) => {
            if (!q) return true;
            const hay = [c.title, c.subtitle, ...(c.tags || [])].join(" ").toLowerCase();
            return hay.includes(q);
        });

        return SECTIONS.map((s) => ({
            ...s,
            cards: cards.filter((c) => c.section === s.key),
        })).filter((s) => s.cards.length);
    }

    onSearchInput(ev) {
        this.state.query = ev.target.value || "";
    }

    onCardClick(ev) {
        const cardKey = ev.currentTarget.dataset.cardKey;
        const card = this.allCards.find(c => c.key === cardKey);
        if (!card) return;

        if (card.url) {
            window.location.assign(card.url);
        }
    }

    async onConfigClick() {
        // Mở action cấu hình dashboard cards
        try {
            await this.action.doAction("xxbrc_quick_access_page.action_hr_dashboard_card");
        } catch (error) {
            console.error("Error opening config:", error);
            // Fallback: navigate to list
            window.location.assign("/web#model=hr.dashboard.card&view_type=list");
        }
    }
}

registry.category("actions").add("hr_payroll_quick_access.dashboard", HRPayrollQuickAccessDashboard);
