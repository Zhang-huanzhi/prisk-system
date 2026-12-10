"use client";

import { useCallback, useMemo, useState } from "react";
import {
  configFromPreset,
  configFromReport,
  configsEqual,
  predictRerunTier,
} from "@/lib/formatters";
import type { AuditConfig, PresetItem, Report } from "@/types/audit";

export function useWorkbenchConfig() {
  const [draftConfig, setDraftConfig] = useState<AuditConfig | null>(null);
  const [appliedConfig, setAppliedConfig] = useState<AuditConfig | null>(null);

  const isDirty = useMemo(
    () => !configsEqual(draftConfig, appliedConfig),
    [draftConfig, appliedConfig],
  );

  const predictedTier = useMemo(
    () => (draftConfig ? predictRerunTier(draftConfig, appliedConfig) : "tier2"),
    [draftConfig, appliedConfig],
  );

  const initFromPreset = useCallback((preset: PresetItem): AuditConfig => {
    const nextCfg = configFromPreset(preset);
    setDraftConfig(nextCfg);
    setAppliedConfig(nextCfg);
    return nextCfg;
  }, []);

  const syncFromReport = useCallback((report: Report): AuditConfig => {
    const resolvedCfg = configFromReport(report);
    setDraftConfig(resolvedCfg);
    setAppliedConfig(resolvedCfg);
    return resolvedCfg;
  }, []);

  return {
    draftConfig,
    setDraftConfig,
    appliedConfig,
    isDirty,
    predictedTier,
    initFromPreset,
    syncFromReport,
  };
}
