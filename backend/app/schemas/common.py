from typing import Literal

FindingStatus = Literal[
    "verified_correct",
    "confirmed_calculation_error",
    "potential_regulatory_violation",
    "requires_additional_information",
    "requires_professional_review",
    "unable_to_verify",
]

SeverityLevel = Literal["info", "low", "medium", "high"]

UserRole = Literal["consumer", "business_user", "tax_reviewer", "admin"]

CoverageStatus = Literal["strong", "partial", "arithmetic_only"]

BillStatus = Literal["uploaded", "processing", "needs_review", "analyzed", "failed", "cancelled"]

INDIAN_STATES_AND_UTS: dict[str, str] = {
    "01": "Jammu and Kashmir",
    "02": "Himachal Pradesh",
    "03": "Punjab",
    "04": "Chandigarh",
    "05": "Uttarakhand",
    "06": "Haryana",
    "07": "Delhi",
    "08": "Rajasthan",
    "09": "Uttar Pradesh",
    "10": "Bihar",
    "11": "Sikkim",
    "12": "Arunachal Pradesh",
    "13": "Nagaland",
    "14": "Manipur",
    "15": "Mizoram",
    "16": "Tripura",
    "17": "Meghalaya",
    "18": "Assam",
    "19": "West Bengal",
    "20": "Jharkhand",
    "21": "Odisha",
    "22": "Chhattisgarh",
    "23": "Madhya Pradesh",
    "24": "Gujarat",
    "26": "Dadra and Nagar Haveli and Daman and Diu",
    "27": "Maharashtra",
    "28": "Andhra Pradesh (Old)",
    "29": "Karnataka",
    "30": "Goa",
    "31": "Lakshadweep",
    "32": "Kerala",
    "33": "Tamil Nadu",
    "34": "Puducherry",
    "35": "Andaman and Nicobar Islands",
    "36": "Telangana",
    "37": "Andhra Pradesh",
    "38": "Ladakh",
    "97": "Other Territory",
    "99": "Centre Jurisdiction",
}

UNION_TERRITORIES_WITHOUT_LEGISLATURE = {"04", "26", "31", "35", "38"}
