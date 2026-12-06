import React, {useState} from 'react';
import {Button} from '@astryxdesign/core/Button';

export function EngineeringRequests({aliases, read, busy}) {
  const [items, setItems] = useState([]);
  const [plan, setPlan] = useState(null);
  function list() {
    read('/api/requests', payload => setItems(payload.items));
  }
  function submit(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    read('/api/requests', payload => setItems(existing => [payload, ...existing.filter(item => item.id !== payload.id)]), {
      method: 'POST',
      body: JSON.stringify(values),
    });
  }
  function decide(choice) {
    read('/api/plans/' + plan.id + '/decision', setPlan, {
      method: 'POST', body: JSON.stringify({revision: plan.revision, choice}),
    });
  }
  function downloadEvidence() {
    read('/api/plans/' + plan.id + '/evidence', payload => {
      const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], {type: 'application/json'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = 'nexus-plan-' + plan.id + '.json';
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }
  return <div className="request-pane" aria-labelledby="request-title">
    <h3 id="request-title">Engineering requests</h3>
    <form onSubmit={submit}>
      <div className="repo-actions"><label>Repository <select name="repository" required>{aliases.map(alias => <option key={alias}>{alias}</option>)}</select></label>
      <label>Category <select name="kind" defaultValue="bug"><option>bug</option><option>incident</option><option>feature</option><option>performance</option><option>defensive-review</option></select></label>
      <label>Priority <select name="priority" defaultValue="normal"><option>low</option><option>normal</option><option>high</option><option>urgent</option></select></label></div>
      <label>Title <input name="title" required minLength={3} maxLength={140} /></label>
      <label>Details <textarea name="details" rows={4} required minLength={8} maxLength={5000} /></label>
      <div className="repo-actions"><Button type="submit" label="Create request" variant="primary" isDisabled={busy} /><Button type="button" label="Refresh history" variant="secondary" isDisabled={busy} onClick={list}/></div>
    </form>
    {items.length > 0 && <ul className="request-list">{items.map(item => <li key={item.id}><strong>{item.title}</strong><p>{item.repository} ? {item.kind} ? {item.priority}</p><details><summary>Details</summary><p>{item.details}</p></details><Button label="Prepare review plan" variant="secondary" onClick={() => read('/api/requests/' + item.id + '/plan', setPlan, {method: 'POST'})} isDisabled={busy} /></li>)}</ul>}
    {plan && <section className="repo-result" aria-live="polite"><h3>Review plan</h3>
      <p>{plan.report.request_title} ? {plan.status.replaceAll('_', ' ')}</p>
      <p>{plan.report.finding}</p><p>Pinned commit <code>{plan.revision.slice(0, 12)}</code></p>
      {plan.report.investigation && <details>
        <summary>Pinned source and test leads</summary>
        <p>{plan.report.investigation.scope}</p>
        <p>{plan.report.investigation.source_paths_examined} source and test paths checked.</p>
        {[['Source leads', plan.report.investigation.source_leads], ['Test leads', plan.report.investigation.test_leads]].map(([label, leads]) =>
          <div key={label}><strong>{label}</strong>
            {leads.length === 0 ? <p>No matching paths.</p> :
              <ul>{leads.map(lead => <li key={lead.path}><code>{lead.path}</code></li>)}</ul>}
          </div>
        )}
      </details>}
      <ol>{plan.report.steps.map(step => <li key={step}>{step}</li>)}</ol>
      {plan.status === 'awaiting_review' && <div className="repo-actions">
        <Button label="Approve plan" variant="primary" onClick={() => decide('approve')} isDisabled={busy} />
        <Button label="Reject plan" variant="secondary" onClick={() => decide('reject')} isDisabled={busy} />
      </div>}
      {plan.decision && <p>Recorded by {plan.decision.actor} ? {new Date(plan.decision.at).toLocaleString()}</p>}
      <Button label="Download plan evidence" variant="secondary" onClick={downloadEvidence} isDisabled={busy} />
      <p>This decision is for the plan only. It does not edit code, run a model, or publish anything.</p>
    </section>}
  </div>;
}
