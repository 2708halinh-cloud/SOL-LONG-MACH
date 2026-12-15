import { isSha256 } from "./canonical.mjs";

export class RealityGate {
  classifyFact(evidence) {
    const valid = Boolean(
      evidence &&
      typeof evidence.source_ref === "string" && evidence.source_ref.length > 0 &&
      isSha256(evidence.sha256) &&
      evidence.readback === "PASS" &&
      typeof evidence.provider_receipt === "string" && evidence.provider_receipt.length > 0
    );
    return valid
      ? { state: "FACT_VERIFIED", mapping_or_reality: "REALITY", source_ref: evidence.source_ref, sha256: evidence.sha256 }
      : { state: "UNVERIFIED", mapping_or_reality: "NOT_DECIDED_BY_AGENT", reason: "R-000_EVIDENCE_REQUIREMENTS_NOT_MET" };
  }

  classifyMapping({ sourceRefs = [], transformation = null } = {}) {
    if (!Array.isArray(sourceRefs) || sourceRefs.length === 0 || !transformation) {
      return { state: "UNVERIFIED_MAPPING", mapping_or_reality: "NOT_DECIDED_BY_AGENT" };
    }
    return { state: "DERIVED_MAPPING", mapping_or_reality: "MAPPING", source_refs: sourceRefs, transformation };
  }

  simulationPreview({ scenario, expectedEffect }) {
    return {
      state: "SIMULATION_ONLY",
      label: "ILLUSION_PREVIEW_NOT_REALITY",
      external_effect: false,
      scenario: String(scenario ?? ""),
      expected_effect: String(expectedEffect ?? "")
    };
  }

  verifyUnlock() {
    return { unlocked: false, state: "LOCKED", reason: "OS_SECURE_STORE_ADAPTER_NOT_BOUND" };
  }
}
