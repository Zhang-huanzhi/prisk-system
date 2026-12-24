"""PackRegistry: manifest validation, DAG cycle detection, topological ordering, and requires closure."""

from __future__ import annotations

from dataclasses import replace
from typing import Iterable

from .contracts import (
    PACK_ID_PATTERN,
    GatekeeperHook,
    PackCollectorSpec,
    PackManifest,
    RuntimeRuleBinding,
)


def _normalize_manifests(manifests: Iterable[PackManifest]) -> dict[str, PackManifest]:
    by_id: dict[str, PackManifest] = {}
    for manifest in manifests:
        pid = manifest.pack_id
        if not PACK_ID_PATTERN.fullmatch(pid):
            raise ValueError(f"非法 pack_id（需匹配 ^[a-z][a-z0-9_]*$）: {pid!r}")
        if pid in by_id:
            raise ValueError(f"PackRegistry 存在重复 pack_id: {pid}")
        if len(set(manifest.requires)) != len(manifest.requires):
            raise ValueError(f"Pack {pid} 的 requires 存在重复项: {manifest.requires}")
        for req in manifest.requires:
            if req == pid:
                raise ValueError(f"Pack {pid} 不能依赖自身")
            if not PACK_ID_PATTERN.fullmatch(req):
                raise ValueError(f"Pack {pid} 声明了非法依赖 pack_id: {req!r}")
        by_id[pid] = manifest
    for pid, manifest in by_id.items():
        missing = [req for req in manifest.requires if req not in by_id]
        if missing:
            raise ValueError(f"Pack {pid} 缺少前置依赖 pack: {sorted(missing)}")
    return by_id


def _topological_order(by_id: dict[str, PackManifest]) -> tuple[PackManifest, ...]:
    """Return deterministic topological order (dependencies first, always_on first, stable tie-break)."""
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=visited
    ordered_ids: list[str] = []
    # Sort roots so always_on packs come first, preserving deterministic lexicographic order within tiers.
    visit_keys = sorted(by_id, key=lambda pid: (0 if by_id[pid].always_on else 1, pid))

    def dfs(pid: str, stack: list[str]) -> None:
        mark = state.get(pid, 0)
        if mark == 2:
            return
        if mark == 1:
            cycle_start = stack.index(pid)
            cycle = " -> ".join([*stack[cycle_start:], pid])
            raise ValueError(f"PackRegistry 检测到依赖环: {cycle}")
        state[pid] = 1
        stack.append(pid)
        for req in sorted(by_id[pid].requires):
            dfs(req, stack)
        stack.pop()
        state[pid] = 2
        ordered_ids.append(pid)

    for pid in visit_keys:
        dfs(pid, [])
    return tuple(by_id[pid] for pid in ordered_ids)


class PackRegistry:
    """Validated DAG registry of Rule Pack manifests."""

    def __init__(self, manifests: Iterable[PackManifest]) -> None:
        by_id = _normalize_manifests(manifests)
        ordered = _topological_order(by_id)

        seen_rules: dict[str, str] = {}
        seen_collectors: set[str] = set()
        normalized_manifests: list[PackManifest] = []

        for manifest in ordered:
            bound_ids: set[str] = set()
            normalized_bindings: list[RuntimeRuleBinding] = []
            for binding in manifest.bindings:
                if binding.pack and binding.pack != manifest.pack_id:
                    raise ValueError(
                        f"规则绑定 {binding.rule_id} 声明 pack={binding.pack!r}，与所属 manifest={manifest.pack_id!r} 不一致"
                    )
                if binding.rule_id in seen_rules:
                    raise ValueError(
                        f"规则 ID {binding.rule_id} 同时出现在 pack {seen_rules[binding.rule_id]!r} 与 {manifest.pack_id!r}"
                    )
                seen_rules[binding.rule_id] = manifest.pack_id
                bound_ids.add(binding.rule_id)
                normalized_bindings.append(replace(binding, pack=manifest.pack_id))

            for collector_spec in manifest.collectors:
                if collector_spec.name in seen_collectors:
                    raise ValueError(f"PackRegistry 存在重复收集器名称: {collector_spec.name}")
                seen_collectors.add(collector_spec.name)

            for hook in manifest.gatekeeper_hooks:
                if hook.rule_id not in bound_ids:
                    raise ValueError(
                        f"Pack {manifest.pack_id} 的 GatekeeperHook 引用了未在本包绑定的规则: {hook.rule_id}"
                    )

            normalized_manifests.append(replace(manifest, bindings=tuple(normalized_bindings)))

        self._ordered: tuple[PackManifest, ...] = tuple(normalized_manifests)
        self._by_id: dict[str, PackManifest] = {m.pack_id: m for m in self._ordered}
        self._binding_pack_map: dict[str, str] = seen_rules

    def manifests(self) -> tuple[PackManifest, ...]:
        return self._ordered

    def manifest(self, pack_id: str) -> PackManifest | None:
        return self._by_id.get(pack_id)

    def pack_ids(self) -> tuple[str, ...]:
        return tuple(m.pack_id for m in self._ordered)

    def always_on_packs(self) -> tuple[str, ...]:
        return tuple(m.pack_id for m in self._ordered if m.always_on)

    def expand_requires(self, pack_ids: Iterable[str]) -> tuple[str, ...]:
        """Compute transitive ``requires`` closure in canonical topological order."""
        selected: set[str] = set()
        queue = list(pack_ids)
        while queue:
            pid = queue.pop()
            if pid not in self._by_id:
                raise ValueError(f"未知 rule pack: {pid}")
            if pid in selected:
                continue
            selected.add(pid)
            queue.extend(self._by_id[pid].requires)
        return tuple(m.pack_id for m in self._ordered if m.pack_id in selected)

    def all_bindings(self) -> tuple[RuntimeRuleBinding, ...]:
        out: list[RuntimeRuleBinding] = []
        for manifest in self._ordered:
            out.extend(manifest.bindings)
        return tuple(out)

    def binding_pack_map(self) -> dict[str, str]:
        return dict(self._binding_pack_map)

    def all_collectors(self) -> tuple[PackCollectorSpec, ...]:
        out: list[PackCollectorSpec] = []
        for manifest in self._ordered:
            out.extend(manifest.collectors)
        return tuple(out)

    def all_gatekeeper_hooks(self, *, enabled_rules: Iterable[str] | None = None) -> tuple[GatekeeperHook, ...]:
        enabled_set = set(enabled_rules) if enabled_rules is not None else None
        hooks: list[GatekeeperHook] = []
        for manifest in self._ordered:
            for hook in manifest.gatekeeper_hooks:
                if enabled_set is None or hook.rule_id in enabled_set:
                    hooks.append(hook)
        return tuple(hooks)

    def filter_packs(self, pack_ids: Iterable[str], *, include_always_on: bool = False) -> PackRegistry:
        """Return a new PackRegistry containing only the closed subset of packs."""
        requested = list(pack_ids)
        if include_always_on:
            requested.extend(self.always_on_packs())
        closed = set(self.expand_requires(requested))
        return PackRegistry([m for m in self._ordered if m.pack_id in closed])
