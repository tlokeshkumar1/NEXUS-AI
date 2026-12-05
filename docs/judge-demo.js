"use strict";

const setText = (id, value) => { document.getElementById(id).textContent = value; };

async function loadEvidence() {
  try {
    const response = await fetch("demo-evidence.json");
    if (!response.ok) throw new Error("Evidence unavailable");
    const evidence = await response.json();
    const baseline = evidence.baseline;
    const fixed = evidence.reference_fix;
    if (!evidence.verified || baseline.tests_sha256 !== fixed.tests_sha256) {
      throw new Error("Unverified evidence");
    }
    const format = (run) =>
      `${run.tests - run.failures.length - run.errors.length - run.skipped} of ${run.tests} passed`;
    setText("baseline", format(baseline));
    setText("reference", format(fixed));
    setText("status", "Identical tests in both runs. No live Codex edit is claimed.");
    setText("failed", baseline.failures.join(", "));
    setText("patch", evidence.diff);
    setText("digest", baseline.tests_sha256);
  } catch {
    setText("baseline", "Unavailable");
    setText("reference", "Unavailable");
    setText("status", "The recorded evidence could not be verified. No test result is shown.");
  }
}

loadEvidence();
