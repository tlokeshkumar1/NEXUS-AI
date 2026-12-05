"use strict";

const setText = (id, value) => { document.getElementById(id).textContent = value; };

function renderRun(evidence, prefix = "") {
  const baseline = evidence?.baseline;
  const fixed = evidence?.reference_fix;
  if (!evidence?.verified || baseline.tests_sha256 !== fixed.tests_sha256) {
    throw new Error("Unverified evidence");
  }
  const format = (run) =>
    `${run.tests - run.failures.length - run.errors.length - run.skipped} of ${run.tests} passed`;
  setText(prefix + "baseline", format(baseline));
  setText(prefix + "reference", format(fixed));
  setText(prefix + "status", "Identical tests in both runs. No live Codex edit is claimed.");
  setText(prefix + "failed", baseline.failures.join(", "));
  setText(prefix + "patch", evidence.diff);
  setText(prefix + "digest", baseline.tests_sha256);
}

async function loadEvidence() {
  try {
    const response = await fetch("demo-evidence.json");
    if (!response.ok) throw new Error("Evidence unavailable");
    const evidence = await response.json();
    renderRun(evidence);
    renderRun(evidence.pagination, "paging-");
  } catch {
    for (const prefix of ["", "paging-"]) {
      for (const id of ["baseline", "reference"]) setText(prefix + id, "Unavailable");
      for (const id of ["failed", "patch", "digest"]) setText(prefix + id, "");
      setText(prefix + "status", "The recorded evidence could not be verified.");
    }
  }
}

loadEvidence();
