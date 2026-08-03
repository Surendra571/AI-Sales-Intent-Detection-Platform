from enum import Enum


class SignalCategory(str, Enum):
    HIRING = "hiring"
    COMPLAINT = "complaint"
    TECH_STACK = "tech_stack"
    FUNDING = "funding"
    EXPANSION = "expansion"
    LEADERSHIP_CHANGE = "leadership_change"
    PRODUCT_LAUNCH = "product_launch"
    WAREHOUSE_EXPANSION = "warehouse_expansion"
    RETURNS_POLICY_CHANGE = "returns_policy_change"
    SHIPPING_DELAY_MENTION = "shipping_delay_mention"
