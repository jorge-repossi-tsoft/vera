export type Metric = {
  id: string;
  label: string;
  value: number | null;
  unit: string;
  formula: string;
  source: string;
  period: string;
  denominator: number | null;
};

export type AISummary = {
  mode: string;
  provider?: string;
  proposals?: number;
  dropped?: number;
  warnings?: string[];
  usage?: Record<string, number>;
  files_sent?: string[];
  dossier_tokens_estimate?: number;
};

export type Snapshot = {
  run: {
    run_id: string;
    project_name?: string;
    source_root?: string;
    finished_at: string;
    duration_ms: number;
    limitations: string[];
  };
  metrics: Metric[];
  home: { headline: string; subtitle: string; facts: string[]; trend: string };
  errors: Record<string, unknown>[];
  broken_functionality: Record<string, unknown>[];
  bugs: Record<string, unknown>[];
  security: Record<string, unknown>[];
  security_coverage: Record<string, unknown>[];
  vulnerabilities: Record<string, unknown>[];
  quality: Record<string, unknown>[];
  usability: Record<string, unknown>[];
  scalability: {
    static: Record<string, unknown>;
    benchmark: {
      status?: string;
      measurement_quality?: string;
      command?: string | string[] | null;
      workload?: {
        kind?: string;
        name?: string | null;
        target?: string | null;
        declared?: boolean;
      };
      results: {
        input_size: number;
        median_ms: number;
        peak_memory_bytes: number;
      }[];
      observed_ratio_largest_to_smallest: number | null;
      throughput?: number | null;
      errors?: number | null;
      p50_ms?: number | null;
      p95_ms?: number | null;
      p99_ms?: number | null;
      memory_bytes?: number | null;
      interpretation: string;
      warnings?: string[];
      failure_classification?: string | null;
      next_action?: string | null;
      evidence?: Record<string, unknown>;
      comparison?: {
        status?: string;
        reason?: string;
        metrics?: Record<string, {
          baseline?: number;
          current?: number;
          delta?: number;
          variation_percent?: number | null;
        }>;
      };
      duration_ms?: number | null;
    };
  };
  benchmarks?: Record<string, unknown>[];
  improvements: Record<string, unknown>[];
  skills: Record<string, unknown>[];
  agents: Record<string, unknown>[];
  ai?: AISummary;
  checks: Record<string, unknown>[];
  runtime_services: Record<string, unknown>[];
  program_graph: Record<string, unknown>;
  evidence: Record<string, unknown>[];
  meta: {
    generated_at: string;
    stack?: { primary?: string };
    analysis_scope?: string[];
  };
};
