import React, {useCallback, useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Button} from '@astryxdesign/core/Button';
import {Theme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral/built';
import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import '@astryxdesign/theme-neutral/theme.css';
import './nexus.css';
import {Repositories} from './Repositories.jsx';

function Overview() {
  const [health, setHealth] = useState(null);
  const [status, setStatus] = useState('Checking');
  const check = useCallback(async (signal) => {
    setStatus('Checking');
    try {
      const response = await fetch('/api/health', {signal});
      if (!response.ok) throw new Error('Health unavailable');
      const payload = await response.json();
      if (payload.status !== 'healthy') throw new Error('Unexpected response');
      setHealth(payload);
      setStatus('Healthy');
    } catch (error) {
      if (error.name !== 'AbortError') {setHealth(null); setStatus('Offline');}
    }
  }, []);
  useEffect(() => {
    const request = new AbortController();
    check(request.signal);
    return () => request.abort();
  }, [check]);

  return <div className="frame">
    <aside className="sidebar"><div className="brand"><span aria-hidden="true">N</span><div>NEXUS <b>AI</b><small>ENGINEERING OS</small></div></div>
      <nav aria-label="Workspace"><a href="#overview" aria-current="page">Overview</a><a href="#readiness">Readiness</a><a href="#repositories">Repositories</a></nav>
      <div className="rail-note">LOCAL DEVELOPMENT</div>
    </aside>
    <main id="overview"><header className="top"><span>Workspace / Overview</span><strong>Private workspace</strong></header>
      <section className="hero"><p>ENGINEERING WORKSPACE</p><h1>Don't just generate code.<br/><em>Engineer the entire solution.</em></h1><p>Understand the problem, validate the change, and leave the delivery decision with a human.</p></section>
      <section id="readiness" className="card" aria-labelledby="readiness-title"><div><small>SYSTEM READINESS</small><h2 id="readiness-title">Local API</h2><p aria-live="polite">{status}{health ? ' ? SQLite schema ' + health.schema_version : ''}</p></div><Button label="Check status" onClick={() => check(AbortSignal.timeout(5000))} isDisabled={status === 'Checking'} variant="primary" /></section>
      <Repositories />
    </main>
  </div>;
}

createRoot(document.getElementById('root')).render(<Theme theme={neutralTheme}><Overview /></Theme>);
