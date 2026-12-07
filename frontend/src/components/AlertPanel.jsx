import React from 'react';
import { Bell, CheckCircle2, AlertOctagon, AlertTriangle, ShieldCheck } from 'lucide-react';

export default function AlertPanel({ alerts, onAcknowledge, onClearAll }) {
  const getSeverityIcon = (sev) => {
    if (sev === 'CRITICAL') return <AlertOctagon size={16} color="#ef4444" />;
    return <AlertTriangle size={16} color="#f59e0b" />;
  };

  return (
    <div className="card">
      <div className="card-header">
        <div className="card-title">
          <Bell size={18} color="#06b6d4" />
          <span>Campus Leakage Alerts</span>
        </div>
        {alerts && alerts.length > 0 && (
          <button
            onClick={onClearAll}
            className="btn btn-secondary"
            style={{ fontSize: '0.75rem', padding: '4px 10px' }}
          >
            Clear All
          </button>
        )}
      </div>

      <div className="alert-list">
        {!alerts || alerts.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '36px 16px', color: 'var(--text-muted)' }}>
            <ShieldCheck size={36} color="#10b981" style={{ margin: '0 auto 10px', display: 'block' }} />
            <div style={{ fontWeight: 600, color: '#e2e8f0', fontSize: '0.9rem' }}>No Active Leak Alerts</div>
            <p style={{ fontSize: '0.78rem', marginTop: '4px' }}>
              Zone behavioral profiles are nominal. No persistent off-peak deviations detected.
            </p>
          </div>
        ) : (
          alerts.map((alert) => (
            <div
              key={alert.id}
              className={`alert-item ${alert.severity === 'CRITICAL' ? 'critical' : 'warning'}`}
            >
              <div className="alert-top">
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  {getSeverityIcon(alert.severity)}
                  <span className="alert-title">{alert.zone_name || `Zone #${alert.zone_id}`}</span>
                  <span
                    className={
                      alert.severity === 'CRITICAL' ? 'status-badge status-severe' : 'status-badge status-watch'
                    }
                  >
                    {alert.severity}
                  </span>
                </div>
                <span className="alert-time">
                  {new Date(alert.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                </span>
              </div>

              <div className="alert-msg">{alert.message}</div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '6px' }}>
                {alert.status === 'ACTIVE' ? (
                  <button
                    onClick={() => onAcknowledge(alert.id)}
                    className="btn btn-secondary"
                    style={{ fontSize: '0.72rem', padding: '4px 10px' }}
                  >
                    <CheckCircle2 size={13} color="#10b981" />
                    Acknowledge
                  </button>
                ) : (
                  <span style={{ fontSize: '0.72rem', color: '#10b981', fontWeight: 600 }}>
                    ✓ {alert.status}
                  </span>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

