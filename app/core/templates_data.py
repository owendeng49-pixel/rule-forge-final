from __future__ import annotations

from copy import deepcopy

TEMPLATES = {
    "shipping": {
        "name": "Shipping & Discounts",
        "description": "A sample storefront policy with an intentional same-priority conflict to explore.",
        "inputs": [
            {"name": "order_total", "label": "Order total", "type": "number", "default": 60},
            {"name": "customer_type", "label": "Customer type", "type": "select", "default": "regular", "options": ["regular", "premium", "employee"]},
            {"name": "coupon", "label": "Coupon", "type": "text", "default": ""},
            {"name": "oversized", "label": "Oversized item", "type": "boolean", "default": False},
        ],
        "rules": [
            {"id": "shipping-default", "name": "Default shipping", "description": "Base shipping price.", "priority": 10, "enabled": True, "match": "all", "conditions": [], "actions": [{"field": "shipping_cost", "operation": "set", "value": 8}], "else_actions": []},
            {"id": "free-over-50", "name": "Free shipping over $50", "description": "Orders of at least $50 ship free.", "priority": 100, "enabled": True, "match": "all", "conditions": [{"field": "order_total", "operator": "gte", "value": 50}], "actions": [{"field": "shipping_cost", "operation": "set", "value": 0}], "else_actions": []},
            {"id": "premium-shipping", "name": "Premium free shipping", "description": "Premium members ship free.", "priority": 100, "enabled": True, "match": "all", "conditions": [{"field": "customer_type", "operator": "eq", "value": "premium"}], "actions": [{"field": "shipping_cost", "operation": "set", "value": 0}], "else_actions": []},
            {"id": "oversized", "name": "Oversized surcharge", "description": "Oversized items override normal shipping.", "priority": 200, "enabled": True, "match": "all", "conditions": [{"field": "oversized", "operator": "is_true", "value": True}], "actions": [{"field": "shipping_cost", "operation": "set", "value": 18}], "else_actions": []},
            {"id": "welcome", "name": "WELCOME10 discount", "description": "A 10% welcome discount.", "priority": 120, "enabled": True, "match": "all", "conditions": [{"field": "coupon", "operator": "eq", "value": "WELCOME10"}], "actions": [{"field": "discount_percent", "operation": "set", "value": 10}], "else_actions": []},
            {"id": "employee", "name": "Employee discount", "description": "Employees receive 20% off.", "priority": 120, "enabled": True, "match": "all", "conditions": [{"field": "customer_type", "operator": "eq", "value": "employee"}], "actions": [{"field": "discount_percent", "operation": "set", "value": 20}], "else_actions": []},
        ],
    },
    "refunds": {
        "name": "Refund Eligibility",
        "description": "A clear refund policy with date, condition, and receipt checks.",
        "inputs": [
            {"name": "days_since_purchase", "label": "Days since purchase", "type": "number", "default": 14},
            {"name": "has_receipt", "label": "Has receipt", "type": "boolean", "default": True},
            {"name": "item_condition", "label": "Item condition", "type": "select", "default": "new", "options": ["new", "opened", "damaged"]},
        ],
        "rules": [
            {"id": "refund-default", "name": "Default decision", "description": "Refunds start denied.", "priority": 10, "enabled": True, "match": "all", "conditions": [], "actions": [{"field": "refund_allowed", "operation": "set", "value": False}], "else_actions": []},
            {"id": "refund-window", "name": "Standard refund", "description": "Receipt, 30-day window, and acceptable condition.", "priority": 100, "enabled": True, "match": "all", "conditions": [{"field": "days_since_purchase", "operator": "lte", "value": 30}, {"field": "has_receipt", "operator": "is_true", "value": True}, {"field": "item_condition", "operator": "in", "value": ["new", "opened"]}], "actions": [{"field": "refund_allowed", "operation": "set", "value": True}], "else_actions": []},
            {"id": "damaged-deny", "name": "Damaged item restriction", "description": "Damaged items need manual review.", "priority": 200, "enabled": True, "match": "all", "conditions": [{"field": "item_condition", "operator": "eq", "value": "damaged"}], "actions": [{"field": "refund_allowed", "operation": "set", "value": False}, {"field": "manual_review", "operation": "set", "value": True}], "else_actions": []},
        ],
    },
    "access": {
        "name": "Employee Access",
        "description": "Role and training based access control.",
        "inputs": [
            {"name": "role", "label": "Role", "type": "select", "default": "staff", "options": ["staff", "manager", "admin"]},
            {"name": "training_complete", "label": "Training complete", "type": "boolean", "default": False},
            {"name": "account_active", "label": "Account active", "type": "boolean", "default": True},
        ],
        "rules": [
            {"id": "deny-default", "name": "Deny by default", "description": "Secure starting point.", "priority": 10, "enabled": True, "match": "all", "conditions": [], "actions": [{"field": "access_level", "operation": "set", "value": "none"}], "else_actions": []},
            {"id": "staff", "name": "Staff access", "description": "Active trained staff receive basic access.", "priority": 100, "enabled": True, "match": "all", "conditions": [{"field": "account_active", "operator": "is_true", "value": True}, {"field": "training_complete", "operator": "is_true", "value": True}], "actions": [{"field": "access_level", "operation": "set", "value": "basic"}], "else_actions": []},
            {"id": "manager", "name": "Manager access", "description": "Managers receive elevated access.", "priority": 150, "enabled": True, "match": "all", "conditions": [{"field": "role", "operator": "eq", "value": "manager"}, {"field": "account_active", "operator": "is_true", "value": True}], "actions": [{"field": "access_level", "operation": "set", "value": "manager"}], "else_actions": []},
            {"id": "admin", "name": "Admin access", "description": "Admins receive full access.", "priority": 200, "enabled": True, "match": "all", "conditions": [{"field": "role", "operator": "eq", "value": "admin"}, {"field": "account_active", "operator": "is_true", "value": True}], "actions": [{"field": "access_level", "operation": "set", "value": "full"}], "else_actions": []},
        ],
    },
}


def get_template(template_id: str) -> dict:
    return deepcopy(TEMPLATES[template_id])
