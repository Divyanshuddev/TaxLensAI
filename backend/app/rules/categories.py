from dataclasses import dataclass


@dataclass(frozen=True)
class CategoryDefinition:
    key: str
    label_en: str
    label_hi: str
    coverage_status: str  # strong | partial | arithmetic_only
    jurisdiction_scope: str
    required_fields: tuple[str, ...]
    verification_modules: tuple[str, ...]
    keywords: tuple[str, ...]
    notes: str


BILL_CATEGORIES: list[CategoryDefinition] = [
    CategoryDefinition(
        key="restaurant",
        label_en="Restaurant & Food Bills",
        label_hi="रेस्तरां और भोजन बिल",
        coverage_status="strong",
        jurisdiction_scope="All India (Central GST + CCPA)",
        required_fields=("merchant_name", "invoice_date", "grand_total", "items"),
        verification_modules=("arithmetic", "gst_rate_check", "service_charge_check", "duplicate_check", "gstin_check"),
        keywords=("restaurant", "cafe", "bistro", "kitchen", "dhaba", "food", "dine", "table", "paneer", "biryani", "zomato", "swiggy", "fssai", "service charge", "sac 9963", "996331"),
        notes="Verifies 5% (non-specified premises) vs 18% (specified premises) GST and flags automatic service charges per CCPA 2022 guidelines (upheld Delhi HC Mar 2025). Requires user confirmation of specified-premises status when ambiguous.",
    ),
    CategoryDefinition(
        key="grocery",
        label_en="Grocery Bills",
        label_hi="किराना बिल",
        coverage_status="partial",
        jurisdiction_scope="All India (HSN-dependent GST + Legal Metrology MRP)",
        required_fields=("merchant_name", "invoice_date", "grand_total", "items"),
        verification_modules=("arithmetic", "mrp_check", "duplicate_check", "gstin_check"),
        keywords=("grocery", "supermarket", "mart", "dmart", "bigbasket", "blinkit", "zepto", "instamart", "kirana", "atta", "milk", "rice", "dal", "mrp", "vegetables"),
        notes="Mixed-rate category: exact GST depends on individual item HSN codes (Nil/5%/18%/40% post-Sep 2025). Verifies arithmetic, MRP caps, and duplicates without guessing HSN rates.",
    ),
    CategoryDefinition(
        key="retail",
        label_en="Retail Shopping Receipts",
        label_hi="रिटेल शॉपिंग रसीद",
        coverage_status="partial",
        jurisdiction_scope="All India (HSN-dependent GST + Legal Metrology MRP)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "mrp_check", "duplicate_check", "gstin_check", "fee_review"),
        keywords=("retail", "mall", "apparel", "store", "fashion", "reliance", "croma", "vijay sales", "carry bag", "mrp", "pos", "receipt"),
        notes="Checks arithmetic, MRP overcharging, duplicate charges, and packaging/carry-bag fee disclosures. Item GST verification requires HSN codes.",
    ),
    CategoryDefinition(
        key="ecommerce",
        label_en="E-Commerce Invoices",
        label_hi="ई-कॉमर्स चालान",
        coverage_status="partial",
        jurisdiction_scope="All India (IGST/CGST+SGST by Place of Supply)",
        required_fields=("merchant_name", "invoice_date", "place_of_supply", "grand_total"),
        verification_modules=("arithmetic", "gst_component_check", "duplicate_check", "fee_review", "gstin_check"),
        keywords=("amazon", "flipkart", "myntra", "meesho", "nykaa", "ajio", "marketplace", "order id", "shipping", "platform fee", "convenience fee", "packaging", "place of supply", "igst"),
        notes="Verifies inter-state vs intra-state tax split (IGST vs CGST+SGST), arithmetic, and flags platform/packaging/handling fees for disclosure review.",
    ),
    CategoryDefinition(
        key="electricity",
        label_en="Electricity Bills",
        label_hi="बिजली बिल",
        coverage_status="arithmetic_only",
        jurisdiction_scope="State-specific (SERC Tariff Orders)",
        required_fields=("merchant_name", "billing_period_start", "billing_period_end", "grand_total"),
        verification_modules=("arithmetic", "duplicate_check", "fee_review"),
        keywords=("electricity", "power", "discom", "kwh", "units consumed", "meter", "bescom", "tata power", "adani electricity", "mahavitaran", "uppcl", "fixed charge", "electricity duty", "fppca", "wheeling"),
        notes="State Electricity Regulatory Commission (SERC) slab tariffs vary by state, consumer category, and billing cycle. Performs arithmetic, duty review, and duplicate/trend analysis without asserting state slab rates lacking local tariff tables.",
    ),
    CategoryDefinition(
        key="water",
        label_en="Water Bills",
        label_hi="पानी बिल",
        coverage_status="arithmetic_only",
        jurisdiction_scope="Municipal / State Board specific",
        required_fields=("merchant_name", "billing_period_start", "grand_total"),
        verification_modules=("arithmetic", "duplicate_check"),
        keywords=("water bill", "jal board", "djb", "bwssb", "sewerage", "kl", "water supply", "municipal water"),
        notes="Tariff slabs depend on local municipal boards. Performs extraction, arithmetic, and period-over-period comparison.",
    ),
    CategoryDefinition(
        key="gas",
        label_en="Gas Bills",
        label_hi="गैस बिल",
        coverage_status="arithmetic_only",
        jurisdiction_scope="City Gas Distribution / State VAT specific",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "duplicate_check", "fee_review"),
        keywords=("png", "lpg", "mahanagar gas", "igl", "adani gas", "indane", "bharat gas", "hp gas", "scm", "cylinder", "piped gas"),
        notes="Natural gas/PNG/LPG taxes vary across VAT and GST regimes. Performs extraction, arithmetic, and billing trend checks.",
    ),
    CategoryDefinition(
        key="mobile_recharge",
        label_en="Mobile Recharge Bills",
        label_hi="मोबाइल रिचार्ज बिल",
        coverage_status="strong",
        jurisdiction_scope="All India (Central GST — SAC 9984)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "gst_rate_check", "gstin_check", "fee_review"),
        keywords=("airtel", "jio", "vi ", "vodafone", "bsnl", "mobile", "prepaid", "postpaid", "recharge", "9984", "telecom", "sim", "talktime"),
        notes="Verifies standard 18% GST under SAC 9984 (including tax-inclusive prepaid decomposition) and checks convenience fees separately.",
    ),
    CategoryDefinition(
        key="internet",
        label_en="Internet & Broadband Bills",
        label_hi="इंटरनेट और ब्रॉडबैंड बिल",
        coverage_status="strong",
        jurisdiction_scope="All India (Central GST — SAC 998422)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "gst_rate_check", "gstin_check", "duplicate_check", "fee_review"),
        keywords=("broadband", "fiber", "fibernet", "act ", "jiofiber", "xstream", "wifi", "internet", "isp", "998422", "mbps"),
        notes="Verifies 18% GST on broadband access charges under SAC 998422 and flags extra charges/deposits for review.",
    ),
    CategoryDefinition(
        key="hospital",
        label_en="Hospital Bills",
        label_hi="अस्पताल बिल",
        coverage_status="partial",
        jurisdiction_scope="All India (Entry 74 Exemption + ₹5,000 Room Rent Rule)",
        required_fields=("merchant_name", "invoice_date", "grand_total", "items"),
        verification_modules=("arithmetic", "gst_rate_check", "duplicate_check", "fee_review", "gstin_check"),
        keywords=("hospital", "clinic", "patient", "ipd", "opd", "icu", "ward", "room rent", "surgeon", "discharge", "doctor", "diagnostic", "pathology", "9993"),
        notes="Checks healthcare GST exemption (Entry 74), ICU exemption, and 5% GST rule on non-ICU room rent > ₹5,000/day. Flags duplicate consumables/procedures for human verification.",
    ),
    CategoryDefinition(
        key="pharmacy",
        label_en="Pharmacy & Medicine Bills",
        label_hi="फार्मेसी और दवाई बिल",
        coverage_status="partial",
        jurisdiction_scope="All India (HSN-specific GST + Drug MRP)",
        required_fields=("merchant_name", "invoice_date", "grand_total", "items"),
        verification_modules=("arithmetic", "mrp_check", "duplicate_check", "gstin_check"),
        keywords=("pharmacy", "chemist", "apollo pharmacy", "medplus", "1mg", "pharmeasy", "tablet", "capsule", "syrup", "batch", "expiry", "drug lic", "rx", "medicine"),
        notes="Verifies arithmetic, MRP limits, and duplicate medicines. Exact GST depends on HSN/life-saving drug notification schedules.",
    ),
    CategoryDefinition(
        key="hotel",
        label_en="Hotel Invoices",
        label_hi="होटल चालान",
        coverage_status="strong",
        jurisdiction_scope="All India (GST 2.0 Effective 22 Sep 2025)",
        required_fields=("merchant_name", "invoice_date", "grand_total", "items"),
        verification_modules=("arithmetic", "gst_rate_check", "service_charge_check", "gstin_check", "duplicate_check"),
        keywords=("hotel", "resort", "inn", "stay", "room tariff", "check-in", "check-out", "nights", "oyo", "taj", "marriott", "996311", "accommodation"),
        notes="Date-aware: rooms ≤ ₹7,500/night taxed at 12% pre-2025-09-22 and 5% (no ITC) from 2025-09-22; rooms > ₹7,500/night at 18%. Checks F&B/service charges separately.",
    ),
    CategoryDefinition(
        key="travel",
        label_en="Travel & Transport Invoices",
        label_hi="यात्रा चालान",
        coverage_status="arithmetic_only",
        jurisdiction_scope="All India (Mode-dependent GST — Air/Rail/Cab)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "duplicate_check", "fee_review", "gstin_check"),
        keywords=("flight", "indigo", "air india", "spicejet", "irctc", "train", "uber", "ola", "rapido", "bus", "pnr", "boarding", "fare", "makemytrip", "cleartrip"),
        notes="GST depends heavily on transport class, economy vs business, and e-commerce operator rules. Performs arithmetic, convenience-fee review, and duplicate checks.",
    ),
    CategoryDefinition(
        key="fuel",
        label_en="Fuel Receipts",
        label_hi="ईंधन रसीद",
        coverage_status="arithmetic_only",
        jurisdiction_scope="State-specific (Outside GST — Excise + State VAT)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "duplicate_check"),
        keywords=("petrol", "diesel", "indian oil", "hpcl", "bpcl", "shell", "litre", "ltr", "nozzle", "density", "fuel station", "cng"),
        notes="Petrol and diesel remain outside GST and subject to state-specific VAT and excise duties. Checks qty × rate arithmetic and duplicates.",
    ),
    CategoryDefinition(
        key="vehicle",
        label_en="Vehicle Purchase Invoices",
        label_hi="वाहन खरीद चालान",
        coverage_status="arithmetic_only",
        jurisdiction_scope="Central GST + State RTO/Road Tax",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "fee_review", "gstin_check"),
        keywords=("ex-showroom", "rto", "chassis", "engine no", "dealer", "motors", "automobiles", "fastag", "hypothecation", "car", "motorcycle", "scooter", "ev "),
        notes="Vehicle GST/cess depends on engine capacity, fuel type, length, and GST 2.0 effective date; RTO tax varies by state. Performs arithmetic and handling/accessory fee review.",
    ),
    CategoryDefinition(
        key="insurance",
        label_en="Insurance Documents",
        label_hi="बीमा दस्तावेज़",
        coverage_status="partial",
        jurisdiction_scope="All India (GST 2.0 Individual Life/Health Exemption)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "gst_rate_check", "gstin_check"),
        keywords=("insurance", "policy", "premium", "lic", "hdfc ergo", "icici lombard", "star health", "sum insured", "endorsement", "99713", "health policy", "motor policy"),
        notes="Date- and policy-type-aware: general/motor/group policies at 18%; individual life/health policies flagged for 0% exemption review post-2025-09-22.",
    ),
    CategoryDefinition(
        key="government_fee",
        label_en="Government Service Receipts",
        label_hi="सरकारी सेवा रसीद",
        coverage_status="arithmetic_only",
        jurisdiction_scope="Central / State Department specific",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "duplicate_check"),
        keywords=("challan", "treasury", "passport", "parivahan", "municipal fee", "govt of india", "receipt no", "e-challan", "application fee"),
        notes="Statutory government fees vary by department and state schedule. Verifies arithmetic and records receipt details.",
    ),
    CategoryDefinition(
        key="property_registration",
        label_en="Property Registration Documents",
        label_hi="संपत्ति पंजीकरण दस्तावेज़",
        coverage_status="arithmetic_only",
        jurisdiction_scope="State-specific (Stamp Duty & Registration Act)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "fee_review"),
        keywords=("stamp duty", "registration fee", "sub-registrar", "conveyance", "sale deed", "igrs", "e-stamp", "property", "mutation"),
        notes="Stamp duty and registration fees are strictly state-specific and depend on gender, municipal area, and circle rate. Performs arithmetic verification only.",
    ),
    CategoryDefinition(
        key="education",
        label_en="Educational Institution Fees",
        label_hi="शैक्षणिक संस्थान शुल्क",
        coverage_status="partial",
        jurisdiction_scope="All India (Entry 66 Exemption)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "gst_rate_check", "duplicate_check"),
        keywords=("school", "college", "university", "tuition", "semester", "admission fee", "exam fee", "hostel fee", "institute", "academy", "9992"),
        notes="Checks Entry 66 exemption notice if GST is charged by a recognized school/university; flags coaching centres as separate taxable category (18%).",
    ),
    CategoryDefinition(
        key="subscription",
        label_en="Subscription Invoices",
        label_hi="सब्सक्रिप्शन चालान",
        coverage_status="strong",
        jurisdiction_scope="All India (SAC 998314 / 998439 / OIDAR)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "gst_rate_check", "duplicate_check", "gstin_check"),
        keywords=("subscription", "saas", "monthly plan", "annual plan", "netflix", "spotify", "aws", "google cloud", "microsoft 365", "adobe", "renewal", "oidar", "998314"),
        notes="Verifies standard 18% GST on digital/SaaS subscriptions and flags duplicate recurring billing.",
    ),
    CategoryDefinition(
        key="banking",
        label_en="Banking Service Charges",
        label_hi="बैंकिंग सेवा शुल्क",
        coverage_status="strong",
        jurisdiction_scope="All India (SAC 9971 — 18% on fees, 0% on interest)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "gst_rate_check", "duplicate_check", "gstin_check"),
        keywords=("bank", "hdfc bank", "icici bank", "sbi", "axis bank", "kotak", "processing fee", "card fee", "annual fee", "sms charge", "minimum balance", "penal charge", "9971"),
        notes="Verifies 18% GST on explicit banking service charges while noting loan/deposit interest is exempt (Entry 27).",
    ),
    CategoryDefinition(
        key="professional",
        label_en="Professional Service Invoices",
        label_hi="पेशेवर सेवा चालान",
        coverage_status="strong",
        jurisdiction_scope="All India (SAC 9982 / 9983 — 18% standard)",
        required_fields=("merchant_name", "invoice_date", "grand_total"),
        verification_modules=("arithmetic", "gst_rate_check", "gstin_check", "duplicate_check"),
        keywords=("consulting", "advisory", "chartered accountant", "retainer", "professional fee", "legal", "advocate", "audit fee", "design", "development", "9982", "9983"),
        notes="Verifies 18% GST on standard professional/consulting services; flags advocate RCM possibilities for professional review.",
    ),
]

CATEGORY_MAP: dict[str, CategoryDefinition] = {c.key: c for c in BILL_CATEGORIES}


def get_category_def(key: str | None) -> CategoryDefinition | None:
    if not key:
        return None
    return CATEGORY_MAP.get(key)


def classify_text_category(text: str, merchant_name: str | None = None) -> tuple[str, float, str]:
    """Deterministic keyword classifier returning (category_key, confidence, rationale)."""
    haystack = f"{merchant_name or ''} {text}".lower()
    if not haystack.strip():
        return "unknown", 0.0, "No text extracted to classify category."

    scores: list[tuple[int, str, list[str]]] = []
    for cat in BILL_CATEGORIES:
        matched = [kw for kw in cat.keywords if kw in haystack]
        if matched:
            scores.append((len(matched), cat.key, matched))

    if not scores:
        return "unknown", 0.2, "No strong category indicators matched; please confirm category manually."

    scores.sort(key=lambda item: item[0], reverse=True)
    top_count, top_key, top_matches = scores[0]
    confidence = min(0.95, 0.45 + 0.14 * top_count)
    if len(scores) > 1 and scores[1][0] == top_count:
        confidence = max(0.35, confidence - 0.2)
    rationale = f"Matched keywords: {', '.join(top_matches[:5])}"
    return top_key, round(confidence, 4), rationale
