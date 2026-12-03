from pathlib import Path

from capabilities.inventory import CapabilityScanner


def test_scanner_reads_skill_manifests_without_executing_them(tmp_path: Path) -> None:
    skill = tmp_path / "skills" / "demo" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(
        "---\nname: demo\ndescription: Visual dashboard and security review\nversion: 1.2.3\n---\nDo not execute.\n",
        encoding="utf-8",
    )
    roles = tmp_path / "roles"
    roles.mkdir()
    (roles / "registry.yml").write_text(
        "roles:\n  reviewer:\n    description: Review proposals.\n    permissions:\n      graph/knowledge: read\n",
        encoding="utf-8",
    )

    inventory = CapabilityScanner(skill_roots=(tmp_path / "skills",), agent_roots=(roles,)).scan()

    assert len(inventory.skills) == 1
    assert inventory.skills[0].name == "demo"
    assert inventory.skills[0].version == "1.2.3"
    assert "dashboard-ui" in inventory.skills[0].capability_tags
    assert len(inventory.agents) == 1
    assert inventory.agents[0].name == "reviewer"
    assert any(gap.capability == "sandbox-execution" for gap in inventory.gaps)


def test_default_machine_inventory_finds_installed_skills_and_project_roles() -> None:
    root = Path(__file__).parents[2]
    user_root = Path(r"C:\Users\jorge.repossi")
    scanner = CapabilityScanner(
        skill_roots=(user_root / ".codex" / "skills", user_root / ".agents" / "skills"),
        plugin_roots=(user_root / ".codex" / "plugins" / "cache",),
        agent_roots=(root / ".agents" / "roles",),
    )

    inventory = scanner.scan()

    assert len(inventory.skills) >= 50
    assert {agent.name for agent in inventory.agents} >= {"planner", "executor", "reviewer"}
    assert any(item.name == "impeccable" for item in inventory.skills)
    assert any(gap.status == "partial" for gap in inventory.gaps)
    assert any(gap.status == "missing" for gap in inventory.gaps)
