import React, {useState} from 'react';
import {Button} from '@astryxdesign/core/Button';

export function EngineeringRequests({aliases, read, busy}) {
  const [items, setItems] = useState([]);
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
    {items.length > 0 && <ul className="request-list">{items.map(item => <li key={item.id}><strong>{item.title}</strong><p>{item.repository} ? {item.kind} ? {item.priority}</p><details><summary>Details</summary><p>{item.details}</p></details></li>)}</ul>}
  </div>;
}
