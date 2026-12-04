import { useState } from "react";

export function BenchmarkSetupGuide() {
  const [copied, setCopied] = useState<string | null>(null);
  const packageSnippet = `"scripts": {
  "benchmark": "node scripts/benchmark.js"
}`;
  const runnerSnippet = `const { performance } = require("node:perf_hooks")

function workload(size) {
  let total = 0
  for (let index = 0; index < size; index += 1) total += index
  return total
}

const results = [100, 1000, 5000].map((input_size) => {
  const started = performance.now()
  workload(input_size) // Reemplazá esto por el flujo real del proyecto
  return {
    input_size,
    median_ms: Number((performance.now() - started).toFixed(4)),
    peak_memory_bytes: process.memoryUsage().heapUsed,
  }
})

console.log("VERA_BENCHMARK_JSON " + JSON.stringify({
  workload_type: "synthetic",
  workload_name: "ejemplo de carga",
  target: "reemplazar por el flujo real del proyecto",
  inputs: [100, 1000, 5000],
  results,
  errors: 0,
}))`;

  async function copy(label: string, value: string) {
    await navigator.clipboard?.writeText(value);
    setCopied(label);
    window.setTimeout(
      () => setCopied((current) => (current === label ? null : current)),
      1600,
    );
  }

  return (
    <div className="benchmark-guide">
      <div className="benchmark-guide-heading">
        <div>
          <p className="eyebrow">CÓMO HABILITARLO</p>
          <h3>Agregar un benchmark al proyecto</h3>
          <p>
            VERA necesita un comando seguro, una línea de métricas y el tipo de
            workload para separar una medición sintética de un flujo real.
            Copiá cada bloque en la ubicación indicada.
          </p>
        </div>
        <span className="signal">2 archivos</span>
      </div>
      <div className="benchmark-code-grid">
        <div className="benchmark-code">
          <div>
            <span>
              <code>package.json</code>
            </span>
            <button
              className="ghost-button"
              onClick={() => copy("package", packageSnippet)}
            >
              {copied === "package" ? "Copiado" : "Copiar código"}
            </button>
          </div>
          <pre>{packageSnippet}</pre>
          <small>
            Integralo dentro de la sección existente <code>scripts</code>.
          </small>
        </div>
        <div className="benchmark-code">
          <div>
            <span>
              <code>scripts/benchmark.js</code>
            </span>
            <button
              className="ghost-button"
              onClick={() => copy("runner", runnerSnippet)}
            >
              {copied === "runner" ? "Copiado" : "Copiar código"}
            </button>
          </div>
          <pre>{runnerSnippet}</pre>
          <small>
            Reemplazá <code>workload</code> por la operación real que querés
            medir.
          </small>
        </div>
      </div>
    </div>
  );
}
