import { useState } from "react";
import { AnalyzeProjectDialog } from "./components/analysis/AnalyzeProjectDialog";
import { ConfirmClearDialog } from "./components/history/ConfirmClearDialog";
import { Home } from "./components/home/Home";
import { EmptyDashboard } from "./components/layout/EmptyDashboard";
import { ErrorScreen } from "./components/layout/ErrorScreen";
import { LoadingScreen } from "./components/layout/LoadingScreen";
import { RemoteOnlyShell } from "./components/layout/RemoteOnlyShell";
import { Sidebar } from "./components/layout/Sidebar";
import { Topbar } from "./components/layout/Topbar";
import { RemoteView } from "./components/remote/RemoteView";
import { Scalability } from "./components/scalability/Scalability";
import { DetailDrawer } from "./components/sections/DetailDrawer";
import { SectionView } from "./components/sections/SectionView";
import { SecurityView } from "./components/security/SecurityView";
import { nav } from "./constants/navigation";
import { useAnalysisJob } from "./hooks/useAnalysisJob";
import { useDashboardSnapshot } from "./hooks/useDashboardSnapshot";
import { useProjectActions } from "./hooks/useProjectActions";
import { useSectionRows } from "./hooks/useSectionRows";
import type { SectionKey } from "./interfaces/navigation";

export default function App() {
  const dashboard = useDashboardSnapshot();
  const { snapshot, loading, error, remoteOnly } = dashboard;
  const [section, setSection] = useState<SectionKey>("home");
  const [query, setQuery] = useState("");
  const [selectedRow, setSelectedRow] = useState<Record<
    string,
    unknown
  > | null>(null);
  const [confirmingClear, setConfirmingClear] = useState(false);
  const analysis = useAnalysisJob({
    onRemoteSnapshot: dashboard.showRemoteSnapshot,
    onRemoteOpen: () => setSection("remote"),
  });
  const actions = useProjectActions({
    runId: snapshot?.run.run_id,
    onResult: setSelectedRow,
    onSnapshot: dashboard.setSnapshot,
  });
  const filteredRows = useSectionRows(snapshot, section, query);
  const active = nav.find((item) => item.key === section) ?? nav[0];

  const dialog = {
    status: analysis.analysisStatus,
    job: analysis.analysisJob,
    onClose: analysis.closeAnalyze,
    onSubmitPath: analysis.startAnalysis,
    onSubmitFiles: analysis.startUpload,
    onSubmitRemote: analysis.startRemoteAnalysis,
  };

  if (!snapshot && !error && !loading && !remoteOnly)
    return (
      <EmptyDashboard
        showAnalyze={analysis.showAnalyze}
        onAnalyze={analysis.openAnalyze}
        {...dialog}
      />
    );

  if (!snapshot && remoteOnly && !loading)
    return (
      <RemoteOnlyShell
        showAnalyze={analysis.showAnalyze}
        onAnalyze={analysis.openAnalyze}
        {...dialog}
      />
    );

  if (loading) return <LoadingScreen />;
  if (error || !snapshot) return <ErrorScreen message={error ?? "Sin datos"} />;

  const metric = (id: string) =>
    snapshot.metrics.find((item) => item.id === id);

  async function clearHistory() {
    // La confirmación la hace ConfirmClearDialog antes de llamar a esta función.
    if (await dashboard.clear()) {
      setSelectedRow(null);
      analysis.reset();
    }
    setConfirmingClear(false);
  }

  return (
    <div className="app-shell">
      <Sidebar
        run={snapshot.run}
        section={section}
        bugCount={snapshot.bugs.length}
        onSelect={(key) => {
          setSection(key);
          setQuery("");
        }}
      />
      <main className="main-content">
        <Topbar
          title={active.label}
          generatedAt={snapshot.meta.generated_at}
          runId={snapshot.run.run_id}
          onClear={() => setConfirmingClear(true)}
          onAnalyze={analysis.openAnalyze}
        />
        <div className="content-wrap">
          {section === "remote" ? (
            <RemoteView />
          ) : section === "home" ? (
            <Home
              snapshot={snapshot}
              metrics={{
                confirmed: metric("confirmed_bugs"),
                security: metric("security_findings"),
                reproduction: metric("reproduction_rate"),
                improvement: metric("improvement_proposals"),
              }}
              onSelect={setSection}
              onOpen={setSelectedRow}
              onRunCheck={actions.runCheck}
              onPrepareCheck={actions.prepareCheck}
              onRunRuntime={actions.runRuntime}
              onPrepareRuntime={actions.prepareRuntime}
              onRunBenchmark={actions.runBenchmark}
              runningCheck={actions.runningCheck}
              preparingCheck={actions.preparingCheck}
              runningRuntime={actions.runningRuntime}
              preparingRuntime={actions.preparingRuntime}
              runningBenchmark={actions.runningBenchmark}
            />
          ) : section === "scalability" ? (
            <Scalability
              data={snapshot.scalability}
              benchmarks={snapshot.benchmarks ?? []}
              onRunBenchmark={actions.runBenchmark}
              runningBenchmark={actions.runningBenchmark}
            />
          ) : section === "security" ? (
            <SecurityView
              coverage={snapshot.security_coverage}
              findings={filteredRows}
              query={query}
              setQuery={setQuery}
              onOpen={setSelectedRow}
            />
          ) : (
            <SectionView
              title={active.label}
              icon={active.icon}
              rows={filteredRows}
              query={query}
              setQuery={setQuery}
              section={section}
              onOpen={setSelectedRow}
            />
          )}
        </div>
        {selectedRow && (
          <DetailDrawer
            row={selectedRow}
            onClose={() => setSelectedRow(null)}
            onRunCheck={actions.runCheck}
            runningCheck={actions.runningCheck}
            onPrepareCheck={actions.prepareCheck}
            preparingCheck={actions.preparingCheck}
            onRunRuntime={actions.runRuntime}
            runningRuntime={actions.runningRuntime}
            onPrepareRuntime={actions.prepareRuntime}
            preparingRuntime={actions.preparingRuntime}
          />
        )}
        {analysis.showAnalyze && <AnalyzeProjectDialog {...dialog} />}
        {confirmingClear && (
          <ConfirmClearDialog
            busy={dashboard.clearing}
            onCancel={() => setConfirmingClear(false)}
            onConfirm={clearHistory}
          />
        )}
      </main>
    </div>
  );
}
