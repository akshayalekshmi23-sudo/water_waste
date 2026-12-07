import React from 'react';
import { Layers, AlertCircle } from 'lucide-react';

export default function ZoneTable({ zones }) {
  const getStatusClass = (status) => {
    switch (status) {
      case 'SEVERE LEAK':
        return 'status-badge status-severe';
      case 'POSSIBLE LEAK':
        return 'status-badge status-possible';
      case 'WATCH':
        return 'status-badge status-watch';
      default:
        return 'status-badge status-normal';
    }
  };

  const getBarColor = (score) => {
    if (score >= 76) return '#ef4444';
    if (score >= 56) return '#f97316';
    if (score >= 31) return '#f59e0b';
    return '#10b981';
  };

  return (
    <div className="card">
      <div className="card-header">
        <div className="card-title">
          <Layers size={18} color="#06b6d4" />
          <span>Campus Zone Status & Anomaly Localization Matrix</span>
        </div>
        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          Ranked by Anomaly Risk
        </span>
      </div>

      <div className="table-responsive">
        <table className="data-table">
          <thead>
            <tr>
              <th>Zone / Building</th>
              <th>Sensor ID</th>
              <th>Current Flow</th>
              <th>Expected Baseline</th>
              <th style={{ width: '180px' }}>Anomaly Score</th>
              <th>Status</th>
              <th>Diagnostic Analysis</th>
            </tr>
          </thead>
          <tbody>
            {!zones || zones.length === 0 ? (
              <tr>
                <td colSpan="7" style={{ textAlign: 'center', padding: '24px', color: 'var(--text-muted)' }}>
                  Loading zone telemetry...
                </td>
              </tr>
            ) : (
              zones.map((zone) => {
                const isProbable = zone.is_probable_leak;
                return (
                  <tr key={zone.zone_id} className={isProbable ? 'highlight-leak' : ''}>
                    <td>
                      <div style={{ fontWeight: 600, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        {isProbable && <AlertCircle size={15} color="#ef4444" />}
                        {zone.zone_name}
                      </div>
                      <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                        {zone.building} • {zone.floor}
                      </div>
                    </td>

                    <td>
                      <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem', background: '#1e293b', padding: '2px 6px', border: '1px solid #334155', borderRadius: '4px' }}>
                        {zone.sensor_code}
                      </span>
                    </td>

                    <td>
                      <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: isProbable ? '#f87171' : '#ffffff' }}>
                        {zone.current_flow_lpm?.toFixed(1)}
                      </span>{' '}
                      <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>L/min</span>
                    </td>

                    <td>
                      <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)' }}>
                        {zone.baseline_expected_lpm?.toFixed(1)} ± {zone.baseline_std?.toFixed(1)}
                      </span>{' '}
                      <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>L/min</span>
                    </td>

                    <td>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', fontFamily: 'var(--font-mono)' }}>
                        <span style={{ color: getBarColor(zone.anomaly_score), fontWeight: 700 }}>
                          {zone.anomaly_score?.toFixed(1)}
                        </span>
                        <span style={{ color: 'var(--text-muted)' }}>/ 100</span>
                      </div>
                      <div className="score-bar-bg">
                        <div
                          className="score-bar-fill"
                          style={{
                            width: `${Math.min(100, Math.max(2, zone.anomaly_score))}%`,
                            background: getBarColor(zone.anomaly_score)
                          }}
                        />
                      </div>
                    </td>

                    <td>
                      <span className={getStatusClass(zone.status)}>{zone.status}</span>
                    </td>

                    <td style={{ fontSize: '0.78rem', color: isProbable ? '#fca5a5' : 'var(--text-secondary)', maxWidth: '320px' }}>
                      {zone.diagnostic_reason}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

