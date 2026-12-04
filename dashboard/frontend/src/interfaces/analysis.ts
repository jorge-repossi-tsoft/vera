export type ProjectFile = File & { webkitRelativePath?: string };

export type AnalysisEvent = {
  at: string;
  phase: string;
  message: string;
  level?: string;
};

export type AnalysisJob = {
  job_id: string;
  status: string;
  phase?: string;
  message?: string;
  progress?: number;
  completed?: number;
  total?: number;
  events?: AnalysisEvent[];
  error?: string;
};
