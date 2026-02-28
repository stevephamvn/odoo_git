/** @odoo-module **/

import { registry } from "@web/core/registry";
import { SelectionField } from "@web/views/fields/selection/selection_field";

export class SelectionWithPlaceholder extends SelectionField {
    /**
     * Ghi đè getter options để chèn placeholder
     */
    get options() {
        const options = super.options;

        // Nếu trường chưa có giá trị, chèn dòng placeholder lên đầu
        if (!this.props.record.data[this.props.name]) {
            const placeholderText = this.props.placeholder || "Chọn giá trị...";
            // [false, text] nghĩa là giá trị rỗng
            return [[false, placeholderText], ...options];
        }
        return options;
    }
}

// 1. Khai báo Template (Dùng lại template gốc của Selection)
SelectionWithPlaceholder.template = "web.SelectionField";

// 2. Khai báo Props (Thuộc tính nhận từ XML)
SelectionWithPlaceholder.props = {
    ...SelectionField.props,
    placeholder: { type: String, optional: true },
};

// 3. ĐÓNG GÓI CHO ODOO 18 (Đây là bước Odoo 16 không có)
export const selectionPlaceholderField = {
    component: SelectionWithPlaceholder,   // Bắt buộc phải có key 'component'
    displayName: "Selection with Placeholder",
    supportedTypes: ["selection"],
};

// 4. Đăng ký vào hệ thống
registry.category("fields").add("selection_placeholder", selectionPlaceholderField);