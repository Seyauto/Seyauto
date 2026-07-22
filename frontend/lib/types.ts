export type Discipline = "law" | "general";
export type CitationStyle = "chicago" | "apa" | "mla" | "oscola";
export type Language = "ar" | "fr" | "en";
export type ProjectStatus =
  | "draft_uploaded"
  | "analyzing"
  | "analyzed"
  | "revising"
  | "revised"
  | "verifying_citations"
  | "optimizing_format"
  | "qa_review"
  | "complete";

export interface Project {
  id: number;
  name: string;
  author: string | null;
  university: string | null;
  discipline: Discipline;
  citation_style: CitationStyle;
  primary_language: Language;
  status: ProjectStatus;
  created_at: string;
  updated_at: string;
}

export interface ChapterSummary {
  id: number;
  order_index: number;
  level: number;
  heading: string;
  numbering: string | null;
  word_count: number;
  status: string;
}

export interface Chapter extends ChapterSummary {
  project_id: number;
  original_text: string;
  revised_text: string | null;
}

export type SourceType = "legislation" | "case_law" | "scholarly" | "other";
export type CitationStatus = "verified" | "unverified" | "inconsistent" | "missing";

export interface Citation {
  id: number;
  project_id: number;
  chapter_id: number | null;
  raw_text: string;
  normalized_text: string | null;
  source_type: SourceType;
  status: CitationStatus;
  is_ai_suggested: boolean;
  issue_notes: string | null;
}

export type FindingCategory =
  | "structure"
  | "argument"
  | "citation"
  | "formatting"
  | "language"
  | "methodology"
  | "duplication"
  | "numbering"
  | "cross_reference"
  | "other";
export type FindingSeverity = "low" | "medium" | "high";
export type FindingStage = "diagnostic" | "qa";

export interface Finding {
  id: number;
  project_id: number;
  chapter_id: number | null;
  stage: FindingStage;
  agent_name: string;
  category: FindingCategory;
  severity: FindingSeverity;
  description: string;
  suggestion: string | null;
  resolved: boolean;
}

export type PipelineStep =
  | "analyze"
  | "revise_language"
  | "strengthen_methodology"
  | "enhance_legal_analysis"
  | "sharpen_critical_thinking"
  | "optimize_structure"
  | "verify_citations"
  | "optimize_formatting"
  | "produce_final_versions"
  | "quality_assurance";

export type RunStatus = "pending" | "running" | "complete" | "failed";

export interface PipelineRun {
  id: number;
  project_id: number;
  step: PipelineStep;
  status: RunStatus;
  summary: string | null;
  error: string | null;
  started_at: string | null;
  finished_at: string | null;
}

export interface ProjectStatusResponse {
  project: Project;
  runs: PipelineRun[];
}

export type DocumentKind =
  | "original_draft"
  | "revised"
  | "supervisor_ready"
  | "print_ready"
  | "editing_log"
  | "citation_report"
  | "bibliography"
  | "formatting_report"
  | "qa_report";

export interface DocumentOut {
  id: number;
  project_id: number;
  kind: DocumentKind;
  filename: string;
  version: number;
  created_at: string;
}

export interface FormattingReport {
  summary: string | null;
  findings: Finding[];
}

export interface QualityReport {
  summary: string | null;
  ready_for_submission: boolean;
  open_findings_count: number;
  unverified_citations_count: number;
  findings: Finding[];
}

export const PIPELINE_STEPS: { step: PipelineStep; label: string }[] = [
  { step: "analyze", label: "1. Analyze document" },
  { step: "revise_language", label: "2. Revise chapters & academic language" },
  { step: "strengthen_methodology", label: "3. Strengthen methodology" },
  { step: "enhance_legal_analysis", label: "4. Enhance legal analysis" },
  { step: "sharpen_critical_thinking", label: "5. Sharpen critical thinking" },
  { step: "optimize_structure", label: "6. Optimize structure & numbering" },
  { step: "verify_citations", label: "7. Verify citations" },
  { step: "optimize_formatting", label: "8. Optimize formatting" },
  { step: "produce_final_versions", label: "9. Produce final versions" },
  { step: "quality_assurance", label: "10. Quality assurance report" },
];

export const DOCUMENT_LABELS: Record<DocumentKind, string> = {
  original_draft: "Original Draft",
  revised: "Revised Thesis",
  supervisor_ready: "Supervisor-Ready Version",
  print_ready: "Print-Ready Version (PDF)",
  editing_log: "Editing Log",
  citation_report: "Citation Consistency Report",
  bibliography: "Bibliography",
  formatting_report: "Formatting Validation Report",
  qa_report: "Quality Assurance Report",
};
