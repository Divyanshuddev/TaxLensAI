export interface UserProfile {
  phone?: string | null;
  state?: string | null;
  city?: string | null;
  address?: string | null;
  preferred_language: "en" | "hi";
  theme: "light" | "dark" | "system";
  gstin?: string | null;
  organization_name?: string | null;
  data_retention_days: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: "consumer" | "business_user" | "tax_reviewer" | "admin";
  is_active: boolean;
  email_verified: boolean;
  ai_consent_given: boolean;
  ai_consent_at?: string | null;
  created_at: string;
  profile?: UserProfile | null;
}

export interface BillCategory {
  key: string;
  label_en: string;
  label_hi: string;
  coverage_status: "strong" | "partial" | "arithmetic_only";
  jurisdiction_scope: string;
  required_fields: string[];
  verification_modules: string[];
  notes: string;
}

export interface BillSummary {
  id: string;
  title: string;
  category: string;
  category_confidence?: number | string | null;
  category_user_override: boolean;
  merchant_name?: string | null;
  merchant_gstin?: string | null;
  invoice_number?: string | null;
  invoice_date?: string | null;
  transaction_state?: string | null;
  grand_total?: number | string | null;
  amount_paid?: number | string | null;
  status: string;
  approval_status: string;
  duplicate_of_bill_id?: string | null;
  created_at: string;
  updated_at: string;
  latest_assessment?: string | null;
  confirmed_discrepancy?: number | string | null;
  potential_discrepancy?: number | string | null;
  evidence_coverage_percent?: number | string | null;
}

export interface BillDocument {
  id: string;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  page_count: number;
  blur_score?: number | string | null;
  is_blurry: boolean;
  ocr_engine_used?: string | null;
  preprocessing_metadata?: {
    warnings?: string[];
    blocks_count?: number;
    blur_score?: number;
    is_blurry?: boolean;
  } | null;
  signed_url?: string | null;
}

export interface BillItem {
  id?: string;
  line_order: number;
  name: string;
  description?: string | null;
  item_type: string;
  quantity: number | string;
  unit?: string | null;
  unit_price?: number | string | null;
  mrp?: number | string | null;
  discount_amount: number | string;
  taxable_value?: number | string | null;
  hsn_code?: string | null;
  sac_code?: string | null;
  declared_gst_rate?: number | string | null;
  cgst_amount?: number | string | null;
  sgst_amount?: number | string | null;
  utgst_amount?: number | string | null;
  igst_amount?: number | string | null;
  cess_amount?: number | string | null;
  line_total?: number | string | null;
  confidence?: number | string | null;
  page_number?: number | null;
  bbox?: { x: number; y: number; w: number; h: number } | null;
  manually_corrected: boolean;
}

export interface ExtractedField {
  id: string;
  field_name: string;
  original_text?: string | null;
  normalized_value?: string | null;
  confidence: number | string;
  page_number: number;
  bbox?: { x: number; y: number; w: number; h: number } | null;
  extraction_method: string;
  manually_corrected: boolean;
  needs_confirmation: boolean;
}

export interface EvidenceReference {
  id: string;
  rule_id?: string | null;
  source_title: string;
  notification_number?: string | null;
  issuing_authority?: string | null;
  official_url?: string | null;
  effective_from?: string | null;
  effective_to?: string | null;
  excerpt?: string | null;
  verification_status: string;
}

export interface AuditFinding {
  id: string;
  bill_item_id?: string | null;
  finding_code: string;
  finding_type: string;
  status: string;
  severity: "info" | "low" | "medium" | "high";
  title: string;
  explanation_en: string;
  explanation_hi?: string | null;
  actual_amount?: number | string | null;
  expected_amount?: number | string | null;
  discrepancy_amount?: number | string | null;
  page_number?: number | null;
  bbox?: { x: number; y: number; w: number; h: number } | null;
  calculation_steps?: Array<Record<string, unknown>> | null;
  recommended_action?: string | null;
  evidence: EvidenceReference[];
}

export interface AuditResult {
  id: string;
  bill_id: string;
  job_id?: string | null;
  version: number;
  amount_paid?: number | string | null;
  expected_payable?: number | string | null;
  actual_tax_total?: number | string | null;
  expected_tax_total?: number | string | null;
  confirmed_discrepancy: number | string;
  potential_discrepancy: number | string;
  total_findings: number;
  evidence_coverage_percent: number | string;
  compliance_assessment: string;
  summary_en: string;
  summary_hi?: string | null;
  recommended_next_steps?: string[] | null;
  limitations?: string[] | null;
  category_coverage_status: string;
  ai_mode: string;
  created_at: string;
  findings: AuditFinding[];
}

export interface BillDetail extends BillSummary {
  merchant_address?: string | null;
  billing_period_start?: string | null;
  billing_period_end?: string | null;
  place_of_supply?: string | null;
  transaction_location?: string | null;
  payment_method?: string | null;
  currency: string;
  is_tax_inclusive: boolean;
  is_inter_state?: boolean | null;
  is_specified_premises?: boolean | null;
  subtotal?: number | string | null;
  discount_total?: number | string | null;
  taxable_value?: number | string | null;
  cgst_total?: number | string | null;
  sgst_total?: number | string | null;
  utgst_total?: number | string | null;
  igst_total?: number | string | null;
  cess_total?: number | string | null;
  service_charge?: number | string | null;
  convenience_fee?: number | string | null;
  delivery_charge?: number | string | null;
  packaging_charge?: number | string | null;
  government_duties?: number | string | null;
  additional_charges?: number | string | null;
  rounding_adjustment?: number | string | null;
  allow_external_ai: boolean;
  notes?: string | null;
  documents: BillDocument[];
  items: BillItem[];
  extracted_fields: ExtractedField[];
  latest_audit?: AuditResult | null;
  latest_job_id?: string | null;
  gstin_check?: GstinResponse | null;
}

export interface GstinResponse {
  gstin: string;
  format_valid: boolean;
  checksum_valid: boolean;
  expected_checksum?: string | null;
  provided_checksum?: string | null;
  state_code?: string | null;
  state_name?: string | null;
  pan_extracted?: string | null;
  pan_valid: boolean;
  entity_type_hint?: string | null;
  registration_entity_number?: string | null;
  verification_status: string;
  status_label: string;
  explanation: string;
  official_verification_url: string;
  legal_name_from_registry?: string | null;
  registration_status_from_registry?: string | null;
  merchant_name_match?: boolean | null;
  provider_used?: string | null;
  errors: string[];
}

export interface GovernmentRule {
  id: string;
  code: string;
  title: string;
  summary_en: string;
  summary_hi?: string | null;
  official_url: string;
  issuing_authority: string;
  notification_number?: string | null;
  relevant_section?: string | null;
  publication_date?: string | null;
  effective_start_date: string;
  effective_end_date?: string | null;
  jurisdiction: string;
  state_code?: string | null;
  category: string;
  hsn_sac_prefixes?: string[] | null;
  rule_type: string;
  tax_rate_percent?: number | string | null;
  cess_rate_percent?: number | string | null;
  conditions_text?: string | null;
  exceptions_text?: string | null;
  supersession_status: string;
  review_status: string;
  is_active: boolean;
  current_version: number;
  is_bookmarked: boolean;
  freshness_label?: string | null;
}

export interface Complaint {
  id: string;
  bill_id?: string | null;
  destination: string;
  official_portal_url?: string | null;
  subject: string;
  body_text: string;
  disputed_amount?: number | string | null;
  references_json?: Array<{ title: string; notification_number?: string; official_url?: string }> | null;
  checklist_json?: string[] | null;
  status: string;
  reference_number?: string | null;
  created_at: string;
  updated_at: string;
  events: Array<{ id: string; event_type: string; status?: string | null; note?: string | null; created_at: string }>;
}

export interface AnalyticsSummary {
  total_bills: number;
  total_spending: number;
  total_tax_paid: number;
  expected_tax_total: number;
  confirmed_discrepancies: number;
  potential_overpayments: number;
  complaints_count: number;
  by_category: Array<{ category: string; amount: number }>;
  by_merchant: Array<{ merchant: string; amount: number }>;
  monthly_trends: Array<{
    month: string;
    spending: number;
    actual_tax: number;
    expected_tax: number;
    discrepancy: number;
    count: number;
  }>;
  frequent_issues: Array<{ issue_type: string; count: number }>;
}
