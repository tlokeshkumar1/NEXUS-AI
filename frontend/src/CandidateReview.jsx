import React, {useState} from 'react';
import {Button} from '@astryxdesign/core/Button';

export function CandidateReview({read, busy}) {
  const [candidate, setCandidate] = useState(null);
  const [handoff, setHandoff] = useState(null);
  const base = '/api/demo/candidates';

  function prepare(scenario) {
    setCandidate(null);
    setHandoff(null);
    read(base, setCandidate, {method: 'POST', timeout: 35000, body: JSON.stringify({scenario})});
  }

  function decide(choice) {
    read(base + '/' + candidate.id + '/decision', setCandidate, {
      method: 'POST', body: JSON.stringify({choice, sha256: candidate.sha256}),
    });
  }

  function savePacket() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(handoff, null, 2)], {type: 'application/json'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'nexus-handoff-' + candidate.id + '.json';
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <section className="request-pane" aria-labelledby="candidate-review-title">
    <h3 id="candidate-review-title">Review a validated demo patch</h3>
    <p>Bundled reference fixes only. No Codex execution or GitHub changes.</p>
    <div className="repo-actions">
      <Button label="Validate CSV candidate" variant="secondary" onClick={() => prepare('csv')} isDisabled={busy} />
      <Button label="Validate pagination candidate" variant="secondary" onClick={() => prepare('pagination')} isDisabled={busy} />
    </div>
    {candidate && <div className="repo-result" aria-live="polite">
      <h4>Candidate verified</h4>
      <p>{candidate.manifest.finding}</p>
      <p>Tests reproduced the baseline failure and passed with this exact fix.</p>
      <pre className="candidate-patch"><code>{candidate.manifest.patch}</code></pre>
      <p>Evidence SHA-256: <code className="candidate-digest">{candidate.sha256}</code></p>
      <p>{candidate.manifest.review}</p>
      {!candidate.decision && <div className="repo-actions">
        <Button label="Approve exact patch" variant="primary" onClick={() => decide('approve')} isDisabled={busy} />
        <Button label="Reject patch" variant="secondary" onClick={() => decide('reject')} isDisabled={busy} />
      </div>}
      {candidate.decision === 'reject' && <p>Rejected. No handoff can be prepared.</p>}
      {candidate.decision === 'approve' && <div className="repo-actions">
        <p>Approved by the local operator.</p>
        <Button label="Prepare local handoff" variant="primary" isDisabled={busy}
          onClick={() => read(base + '/' + candidate.id + '/handoff', setHandoff)} />
      </div>}
      {handoff?.delivery === 'prepared_only' && <div>
        <p>Handoff ready. Nothing pushed to GitHub.</p>
        <Button label="Save evidence packet" variant="secondary" onClick={savePacket} />
      </div>}
    </div>}
  </section>;
}
