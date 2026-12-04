import { useEffect, useState } from "react";
import type {
  Branch,
  Project,
  Provider,
  RemoteReviewMode,
} from "../interfaces/remote";
import {
  fetchBranches,
  fetchProjects,
  fetchProviders,
} from "../services/integrations";

type Options = {
  /** false mientras la pantalla no necesita datos remotos (el diálogo, antes de elegir «Repositorio remoto»). */
  enabled?: boolean;
  /** false cuando la pantalla pide los proveedores por su cuenta y los entrega con applyProviders. */
  loadProviders?: boolean;
  /** Rama base inicial. */
  initialBase?: string;
  /** true: al cambiar de proveedor se limpia la selección mientras cargan los repositorios. */
  resetSelectionOnProviderChange?: boolean;
  /** Si se indica, recibe null al empezar a listar repositorios y el mensaje si falla; si no, un fallo deja la lista vacía. */
  onProjectsError?: (message: string | null) => void;
};

/** Proveedor, repositorio, ramas y modo de revisión para analizar un repositorio remoto. */
export function useRemoteIntegrations({
  enabled = true,
  loadProviders = true,
  initialBase = "",
  resetSelectionOnProviderChange = false,
  onProjectsError,
}: Options = {}) {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [provider, setProvider] = useState("github");
  const [projects, setProjects] = useState<Project[]>([]);
  const [project, setProject] = useState("");
  const [base, setBase] = useState(initialBase);
  const [head, setHead] = useState("");
  const [reviewMode, setReviewMode] = useState<RemoteReviewMode>("branch");
  const [branches, setBranches] = useState<Branch[]>([]);
  const [loadingProjects, setLoadingProjects] = useState(false);
  const [loadingBranches, setLoadingBranches] = useState(false);
  const [branchesError, setBranchesError] = useState<string | null>(null);
  const selectedProvider = providers.find((item) => item.id === provider);
  const selectedRemoteProject = projects.find(
    (item) => item.project_id === project,
  );

  /** Guarda los proveedores y elige el primero que tenga token configurado. */
  function applyProviders(available: Provider[]) {
    setProviders(available);
    const configured = available.find((item) => item.configured);
    if (configured) setProvider(configured.id);
  }

  useEffect(() => {
    if (!loadProviders || !enabled) return;
    fetchProviders()
      .then(applyProviders)
      .catch(() => setProviders([]));
  }, [enabled]);

  useEffect(() => {
    if (!enabled || !selectedProvider?.configured) {
      setProjects([]);
      if (resetSelectionOnProviderChange) setProject("");
      setBranches([]);
      return;
    }
    const controller = new AbortController();
    if (resetSelectionOnProviderChange) {
      setProject("");
      setBase("");
      setHead("");
      setBranches([]);
      setBranchesError(null);
    }
    setLoadingProjects(true);
    onProjectsError?.(null);
    fetchProjects(provider, controller.signal)
      .then((items) => {
        if (controller.signal.aborted) return;
        setProjects(items);
        if (items[0]) chooseProject(items[0].project_id, items);
      })
      .catch((reason) => {
        if (reason?.name === "AbortError") return;
        if (onProjectsError)
          onProjectsError(
            reason instanceof Error
              ? reason.message
              : "No se pudieron listar los repositorios",
          );
        else setProjects([]);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingProjects(false);
      });
    return () => controller.abort();
  }, [enabled, provider, selectedProvider?.configured]);

  useEffect(() => {
    if (!enabled || !selectedProvider?.configured || !project) {
      setBranches([]);
      setBranchesError(null);
      return;
    }
    const controller = new AbortController();
    setLoadingBranches(true);
    setBranchesError(null);
    fetchBranches(provider, project, controller.signal)
      .then((items) => {
        if (controller.signal.aborted) return;
        const defaultBranch =
          selectedRemoteProject?.default_branch || items[0]?.name || "main";
        setBranches(
          items.some((item) => item.name === defaultBranch)
            ? items
            : [{ name: defaultBranch }, ...items],
        );
        setBase(reviewMode === "compare" ? defaultBranch : "");
        setHead(defaultBranch);
      })
      .catch((reason) => {
        if (reason?.name !== "AbortError")
          setBranchesError(
            reason instanceof Error
              ? reason.message
              : "No se pudieron cargar las ramas",
          );
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingBranches(false);
      });
    return () => controller.abort();
  }, [
    enabled,
    provider,
    project,
    selectedProvider?.configured,
    selectedRemoteProject?.default_branch,
    reviewMode,
  ]);

  function chooseProject(nextProject: string, availableProjects = projects) {
    setProject(nextProject);
    setBranches([]);
    setBranchesError(null);
    const selected = availableProjects.find(
      (item) => item.project_id === nextProject,
    );
    const branch = selected?.default_branch || "";
    setBase(reviewMode === "compare" ? branch : "");
    setHead(branch);
  }

  return {
    providers,
    provider,
    setProvider,
    selectedProvider,
    projects,
    project,
    chooseProject,
    selectedRemoteProject,
    base,
    setBase,
    head,
    setHead,
    reviewMode,
    setReviewMode,
    branches,
    loadingProjects,
    loadingBranches,
    branchesError,
    applyProviders,
  };
}
