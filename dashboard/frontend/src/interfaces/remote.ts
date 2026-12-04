export type RemoteReviewMode = "branch" | "compare";

export type Provider = {
  id: string;
  label: string;
  configured: boolean;
  read_only: boolean;
  token_env: string;
};

export type Project = {
  project_id: string;
  name: string;
  full_name: string;
  default_branch: string;
  web_url: string;
  visibility: string;
  updated_at: string;
};

export type Branch = { name: string; protected?: boolean };

export type RemoteLine = {
  kind: string;
  old_line: number | null;
  new_line: number | null;
  text: string;
};

export type RemoteDiff = {
  old_path: string;
  new_path: string;
  status: string;
  additions: number;
  deletions: number;
  binary: boolean;
  hunks: { header: string; lines: RemoteLine[] }[];
};

export type RemoteAnalysis = {
  run: {
    project_name: string;
    status: string;
    base: string;
    head: string;
    mode?: RemoteReviewMode;
    limitations: string[];
  };
  remote: {
    provider: string;
    project: string;
    base: string;
    head: string;
    mode?: RemoteReviewMode;
    comparison: Record<string, unknown>;
  };
  diff: RemoteDiff[];
  quality: Record<string, unknown>[];
  usability: Record<string, unknown>[];
  security: Record<string, unknown>[];
  improvements: Record<string, unknown>[];
  summary: Record<string, number>;
};
