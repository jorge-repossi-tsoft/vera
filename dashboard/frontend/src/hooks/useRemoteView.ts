import { useEffect, useMemo, useState } from "react";
import type { RemoteAnalysis } from "../interfaces/remote";
import {
  analyzeRemote,
  fetchProviders,
  fetchSavedRemoteAnalysis,
} from "../services/integrations";
import { useRemoteIntegrations } from "./useRemoteIntegrations";

/** Página de repositorios remotos: conexión, último análisis guardado, nuevo análisis y diff visible. */
export function useRemoteView() {
  const [error, setError] = useState<string | null>(null);
  const remote = useRemoteIntegrations({
    loadProviders: false,
    initialBase: "main",
    onProjectsError: setError,
  });
  const [running, setRunning] = useState(false);
  const [analysis, setAnalysis] = useState<RemoteAnalysis | null>(null);
  const [selectedFile, setSelectedFile] = useState("");
  const [filter, setFilter] = useState("");

  useEffect(() => {
    Promise.all([fetchProviders(), fetchSavedRemoteAnalysis()])
      .then(([available, saved]) => {
        remote.applyProviders(available);
        if (saved) {
          setAnalysis(saved);
          setSelectedFile(String(saved.diff[0]?.new_path ?? ""));
        }
      })
      .catch((reason) =>
        setError(
          reason instanceof Error
            ? reason.message
            : "No se pudo cargar la conexión remota",
        ),
      );
  }, []);

  const visibleDiff = useMemo(() => {
    const needle = filter.trim().toLowerCase();
    return (
      analysis?.diff.filter(
        (item) =>
          !needle ||
          `${item.new_path} ${item.status}`.toLowerCase().includes(needle),
      ) ?? []
    );
  }, [analysis, filter]);
  const currentDiff =
    visibleDiff.find((item) => item.new_path === selectedFile) ??
    visibleDiff[0];
  const currentFindings = currentDiff
    ? [
        ...(analysis?.quality ?? []),
        ...(analysis?.usability ?? []),
        ...(analysis?.security ?? []),
        ...(analysis?.improvements ?? []),
      ].filter(
        (item) =>
          String(item.file ?? item.source_file ?? "") === currentDiff.new_path,
      )
    : [];

  async function runAnalysis() {
    const { provider, project, base, head, reviewMode } = remote;
    if (!project || !head || (reviewMode === "compare" && !base)) {
      setError(
        "Elegí un repositorio, una referencia base y una referencia objetivo.",
      );
      return;
    }
    setRunning(true);
    setError(null);
    try {
      const payload = await analyzeRemote({
        provider,
        project,
        base: reviewMode === "compare" ? base : "",
        head,
      });
      setAnalysis(payload as RemoteAnalysis);
      setSelectedFile(String(payload.diff?.[0]?.new_path ?? ""));
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "No se pudo analizar el repositorio remoto",
      );
    } finally {
      setRunning(false);
    }
  }

  return {
    remote,
    error,
    running,
    analysis,
    selectedFile,
    setSelectedFile,
    filter,
    setFilter,
    visibleDiff,
    currentDiff,
    currentFindings,
    runAnalysis,
  };
}
