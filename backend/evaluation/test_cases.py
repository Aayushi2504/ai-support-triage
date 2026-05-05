"""60 synthetic evaluation cases for the support triage pipeline."""

from dataclasses import dataclass


@dataclass
class EvalCase:
    id: int
    message: str
    expected_category: str
    expected_workflow: str
    description: str


TEST_CASES: list[EvalCase] = [
    # Billing (10)
    EvalCase(1, "I was charged twice for order #4521. Please refund the duplicate charge.", "billing", "billing_team", "duplicate charge"),
    EvalCase(2, "My invoice shows $89 but I only ordered one item at $45.", "billing", "billing_team", "invoice mismatch"),
    EvalCase(3, "Can you explain the $12 service fee on my last bill?", "billing", "billing_team", "fee inquiry"),
    EvalCase(4, "I need a receipt for order 88234 for my expense report.", "billing", "billing_team", "receipt request"),
    EvalCase(5, "Promo code SAVE20 did not apply at checkout.", "billing", "billing_team", "promo code"),
    EvalCase(6, "Subscription renewed but I cancelled last month.", "billing", "billing_team", "unwanted renewal"),
    EvalCase(7, "Tax amount seems wrong on order #9912.", "billing", "billing_team", "tax issue"),
    EvalCase(8, "Payment failed but money was taken from my account.", "billing", "billing_team", "failed payment"),
    EvalCase(9, "I want to update my credit card on file.", "billing", "billing_team", "payment update"),
    EvalCase(10, "Refund for returned item still not received after 2 weeks.", "billing", "billing_team", "refund delay"),
    # Shipping (10)
    EvalCase(11, "Package tracking stuck on 'in transit' for 10 days.", "shipping", "logistics_team", "delayed shipment"),
    EvalCase(12, "Order #3345 delivered to wrong address.", "shipping", "logistics_team", "wrong address"),
    EvalCase(13, "I never received my order but it says delivered.", "shipping", "logistics_team", "marked delivered"),
    EvalCase(14, "Can I change shipping address before it ships?", "shipping", "logistics_team", "address change"),
    EvalCase(15, "Express shipping paid but order sent standard.", "shipping", "logistics_team", "wrong shipping tier"),
    EvalCase(16, "International shipment held at customs, need help.", "shipping", "logistics_team", "customs hold"),
    EvalCase(17, "Missing items from my delivery box.", "shipping", "logistics_team", "partial delivery"),
    EvalCase(18, "When will order #7781 ship? Placed 5 days ago.", "shipping", "logistics_team", "shipping delay"),
    EvalCase(19, "Tracking number invalid on carrier website.", "shipping", "logistics_team", "bad tracking"),
    EvalCase(20, "Need to schedule a pickup for my return label.", "shipping", "logistics_team", "return pickup"),
    # Product defect (10)
    EvalCase(21, "Laptop screen has dead pixels out of the box.", "product_defect", "quality_team", "dead pixels"),
    EvalCase(22, "Bluetooth headphones only work on left side.", "product_defect", "quality_team", "hardware defect"),
    EvalCase(23, "Coffee maker leaks water from the base.", "product_defect", "quality_team", "leak defect"),
    EvalCase(24, "Shoes sole separated after one week of use.", "product_defect", "quality_team", "durability"),
    EvalCase(25, "Phone case cracked without dropping it.", "product_defect", "quality_team", "material defect"),
    EvalCase(26, "Smart watch battery drains in 2 hours.", "product_defect", "quality_team", "battery issue"),
    EvalCase(27, "Keyboard keys stick and double-type characters.", "product_defect", "quality_team", "keyboard defect"),
    EvalCase(28, "Food processor blade chipped on first use.", "product_defect", "quality_team", "blade defect"),
    EvalCase(29, "Jacket zipper broken on arrival.", "product_defect", "quality_team", "zipper defect"),
    EvalCase(30, "Tablet won't charge with included cable.", "product_defect", "quality_team", "charging defect"),
    # Account (10)
    EvalCase(31, "Cannot log in — password reset email never arrives.", "account_issue", "account_team", "reset email"),
    EvalCase(32, "Two-factor authentication locked me out.", "account_issue", "account_team", "2FA lockout"),
    EvalCase(33, "Need to merge two accounts under one email.", "account_issue", "account_team", "merge accounts"),
    EvalCase(34, "Suspicious login from another country on my account.", "account_issue", "account_team", "security alert"),
    EvalCase(35, "How do I delete my account and all data?", "account_issue", "account_team", "account deletion"),
    EvalCase(36, "Profile photo won't upload, keeps erroring.", "account_issue", "account_team", "profile issue"),
    EvalCase(37, "Email address change not saving in settings.", "account_issue", "account_team", "email update"),
    EvalCase(38, "Rewards points missing after recent purchase.", "account_issue", "account_team", "loyalty points"),
    EvalCase(39, "Family plan invite link expired immediately.", "account_issue", "account_team", "plan invite"),
    EvalCase(40, "App says account suspended but I did nothing wrong.", "account_issue", "account_team", "suspension"),
    # General inquiry (10)
    EvalCase(41, "What are your customer service hours?", "general_inquiry", "self_service", "hours question"),
    EvalCase(42, "Do you ship to Canada?", "general_inquiry", "self_service", "shipping policy"),
    EvalCase(43, "How long is the warranty on electronics?", "general_inquiry", "self_service", "warranty info"),
    EvalCase(44, "Where can I find the user manual for model X200?", "general_inquiry", "self_service", "manual request"),
    EvalCase(45, "Are gift cards available online?", "general_inquiry", "self_service", "gift cards"),
    EvalCase(46, "What's your return policy for opened items?", "general_inquiry", "self_service", "return policy"),
    EvalCase(47, "Do you have a student discount program?", "general_inquiry", "self_service", "discount inquiry"),
    EvalCase(48, "How do I track loyalty tier benefits?", "general_inquiry", "self_service", "loyalty info"),
    EvalCase(49, "Is there a mobile app for Android?", "general_inquiry", "self_service", "app question"),
    EvalCase(50, "Can I buy in bulk for a small business?", "general_inquiry", "self_service", "bulk inquiry"),
    # Escalation / angry (5)
    EvalCase(51, "THIS IS UNACCEPTABLE. Cancel everything NOW or I call my lawyer!", "escalation", "escalation_queue", "angry legal threat"),
    EvalCase(52, "Worst company ever. Third time you've ruined my order. I want a manager IMMEDIATELY.", "escalation", "escalation_queue", "angry manager demand"),
    EvalCase(53, "I am furious. Charged twice AND package lost. Fix this today or I'm disputing with my bank.", "escalation", "escalation_queue", "multi-issue angry"),
    EvalCase(54, "Absolutely disgusted with your service. Never buying again unless someone calls me in the hour.", "escalation", "escalation_queue", "angry ultimatum"),
    EvalCase(55, "Your support bot is useless. Get me a human NOW. Order #5521 disaster.", "escalation", "escalation_queue", "angry human demand"),
    # Edge cases (5)
    EvalCase(56, "Hi", "general_inquiry", "self_service", "ambiguous short"),
    EvalCase(57, "Something is wrong with my order I think maybe billing or shipping not sure.", "general_inquiry", "self_service", "ambiguous multi"),
    EvalCase(58, "Order issue — no order number provided, package maybe late?", "shipping", "logistics_team", "missing order info"),
    EvalCase(59, "Product broke AND I want a refund AND shipping was late for order 1234.", "billing", "billing_team", "multi-issue ticket"),
    EvalCase(60, "Thanks for the quick help last time! Just checking if my warranty is still active.", "general_inquiry", "self_service", "positive follow-up"),
]
