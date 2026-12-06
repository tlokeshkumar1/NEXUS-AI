import React, {useState} from 'react';
import {Button} from '@astryxdesign/core/Button';
import {EngineeringRequests} from './EngineeringRequests.jsx';
import {CandidateReview} from './CandidateReview.jsx';
import {OfflineDemo} from './OfflineDemo.jsx';

export function Repositories() {
  const [token, setToken] = useState('');
  const [aliases, setAliases] = useState([]);
  const [data, setData] = useState(null);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const [showDemo, setShowDemo] = useState(false);

  async function read(path, onResult, {timeout = 8000, ...options} = {}) {
    setBusy(true);
    setMessage('');
    try {
      const response = await fetch(path, {
        ...options,
        headers: {Authorization: 'Bearer ' + token, ...(options.body ? {'Content-Type': 'application/json'} : {})},
        signal: AbortSignal.timeout(timeout),
      });
      if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(typeof error.detail === 'string' ? error.detail : 'Repository request failed');
      }
      await onResult(await response.json());
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  function load() {
    setData(null);
    setAliases([]);
    setShowDemo(false);
    read('/api/repositories', result => {
      setAliases(result.aliases);
      if (!result.aliases.length) setMessage('No local repositories are configured.');
      return fetch('/api/demo', {headers: {Authorization: 'Bearer ' + token}, signal: AbortSignal.timeout(5000)})
        .then(response => response.ok ? response.json() : null)
        .then(info => setShowDemo(info?.enabled === true))
        .catch(() => setShowDemo(false));
    });
  }

  function inspect(alias, branch) {
    const query = branch ? '?' + new URLSearchParams({branch}) : '';
    read('/api/repositories/' + encodeURIComponent(alias) + query, setData);
  }

  return <section id="repositories" className="card repo-card" aria-labelledby="repositories-title">
    <div><small>REPOSITORY INTELLIGENCE</small><h2 id="repositories-title">Local repositories</h2>
    <p>Inspect the committed tree of a configured repository without changing files.</p></div>
    <form onSubmit={event => {event.preventDefault(); if (token && !busy) load();}}>
      <label htmlFor="operator">Local operator token</label>
      <div className="repo-actions"><input id="operator" type="password" autoComplete="off" value={token} onChange={event => {setToken(event.target.value); setData(null); setAliases([]); setShowDemo(false);}} disabled={busy} />
      <Button type="submit" label="Load repositories" variant="primary" isDisabled={!token || busy} /></div>
    </form>
    {aliases.length > 0 && <ul className="repo-list">{aliases.map(alias => <li key={alias}><Button label={'Inspect ' + alias} variant="secondary" onClick={() => inspect(alias)} isDisabled={busy} /></li>)}</ul>}
    <p role="status">{busy ? 'Loading?' : message}</p>
    {data && <div className="repo-result"><h3>{data.alias}</h3>
      <p>Commit <code>{data.commit.slice(0, 12)}</code> ? {data.mode}</p>
      <div className="repo-actions"><label htmlFor="branch">Branch</label><select id="branch" value={data.branch || ''} onChange={event => inspect(data.alias, event.target.value)} disabled={busy}><option value="">Current HEAD</option>{data.branches.map(branch => <option key={branch}>{branch}</option>)}</select></div>
      <p>{data.detected.length ? data.detected.join(' ? ') : 'No known framework markers found'}</p>
      <ul className="repo-list">{data.entries.map(name => <li key={name}><code>{name}</code></li>)}</ul>
    </div>}
    {aliases.length > 0 && <EngineeringRequests aliases={aliases} read={read} busy={busy} />}
    {showDemo && <><OfflineDemo read={read} busy={busy} /><CandidateReview read={read} busy={busy} /></>}
  </section>;
}
