import React, {useState} from 'react';
import {Button} from '@astryxdesign/core/Button';

export function OfflineDemo({read, busy}) {
  const [result, setResult] = useState(null);

  function run() {
    setResult(null);
    read('/api/demo/csv-validation', setResult, {method: 'POST', timeout: 35000});
  }

  function describe(record) {
    const passed = record.tests - record.failures.length - record.errors.length - record.skipped;
    return passed + ' of ' + record.tests + ' passed';
  }

  return <section className="request-pane" aria-labelledby="offline-demo-title">
    <small>OFFLINE DEMO ? SYNTHETIC DATA</small>
    <h3 id="offline-demo-title">CSV regression demo</h3>
    <p>Run the same tests against a broken export and a reference fix. No Codex call or project edits.</p>
    <div className="repo-actions"><Button label="Run offline CSV demo" variant="secondary" onClick={run} isDisabled={busy} /></div>
    {result && <div role="status">
      <strong>{result.verified ? 'Reference fix verified' : 'Validation did not pass'}</strong>
      <p>Broken baseline: {describe(result.baseline)}</p>
      <p>Reference fix: {describe(result.reference_fix)}</p>
      <p>{result.baseline.tests_sha256 === result.reference_fix.tests_sha256 ? 'Identical tests in both runs.' : 'Test hashes differ.'}</p>
      {result.baseline.failures.length > 0 && <details><summary>Baseline failure</summary><ul>{result.baseline.failures.map(name => <li key={name}><code>{name}</code></li>)}</ul></details>}
    </div>}
  </section>;
}
