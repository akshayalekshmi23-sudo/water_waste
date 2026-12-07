import React from 'react';
import { Activity, Cpu, Database, Clock } from 'lucide-react';

export default function SystemStatus({ health, simStatus, modelStatus, lastUpdated }) {
  const isSimRunning = simStatus?.is_running;
  const isHealthy = health?.status === 'healthy';
  const isModelReady = modelStatus?.is_trained;

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap', fontSize: '0.8rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <Database size={15} color={isHealthy ? '#10b981' : '#ef4444'} />
        <span style={{ color: 'var(--text-secondary)' }}>DB:</span>
        <span style={{ color: isHealthy ? '#10b981' : '#ef4444', fontWeight: 600 }}>
          {isHealthy ? 'Connected' : 'Offline'}
        </span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <Cpu size={15} color={isModelReady ? '#06b6d4' : '#f59e0b'} />
        <span style={{ color: 'var(--text-secondary)' }}>Isolation Forest:</span>
        <span style={{ color: isModelReady ? '#06b6d4' : '#f59e0b', fontWeight: 600 }}>
          {isModelReady ? 'Trained & Active' : 'Calibrating'}
        </span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <Activity size={15} color={isSimRunning ? '#10b981' : '#64748b'} />
        <span style={{ color: 'var(--text-secondary)' }}>Simulator:</span>
        <span style={{ color: isSimRunning ? '#10b981' : '#64748b', fontWeight: 600 }}>
          {isSimRunning ? 'Streaming (2.5s)' : 'Paused'}
        </span>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <Clock size={15} color="#94a3b8" />
        <span style={{ color: 'var(--text-muted)' }}>
          {lastUpdated ? new Date(lastUpdated).toLocaleTimeString() : '--:--:--'}
        </span>
      </div>
    </div>
  );
}

