import type { SectionKey } from "../interfaces/navigation";

export const nav: { key: SectionKey; label: string; icon: string }[] = [
  { key: "home", label: "Home", icon: "⌂" },
  { key: "errors", label: "Errores", icon: "!" },
  { key: "broken_functionality", label: "Funcionalidades rotas", icon: "◈" },
  { key: "bugs", label: "Bugs", icon: "×" },
  { key: "security", label: "Seguridad", icon: "⌁" },
  { key: "vulnerabilities", label: "Vulnerabilidades", icon: "△" },
  { key: "quality", label: "Calidad de código", icon: "◌" },
  { key: "usability", label: "Usabilidad", icon: "⌁" },
  { key: "scalability", label: "Escalabilidad", icon: "↗" },
  { key: "improvements", label: "Mejoras", icon: "✦" },
  { key: "skills", label: "Capacidades de VERA", icon: "⌘" },
  { key: "agents", label: "Agentes de VERA", icon: "◎" },
  { key: "checks", label: "Verificaciones", icon: "✓" },
  { key: "runtime", label: "Runtime", icon: "▶" },
  { key: "evidence", label: "Evidencia y trazas", icon: "≡" },
  { key: "remote", label: "Repositorios remotos", icon: "⇄" },
];
