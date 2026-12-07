import React from 'react';
import { Droplet, Radio, AlertTriangle, ShieldCheck, MapPin } from 'lucide-react';

export default function ZoneCard({ summary }) {
  const hasAlerts = summary.active_alerts_count > 0;
  const isSevere = summary.highest_risk_severity === 'SEVERE LEAK';
  const isPossible = summary.highest_risk_severity === 'POSSIBLE LEAK';

  const getStatusBadgeClass = (severity) => {
    switch (severity) {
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

  return (
    <div className="metrics-grid">
      {/* 1. Water Consumption Today */}
      <div className="metric-card">
        <div className="metric-icon-box" style={{ background: 'rgba(2, 132, 199, 0.15)', color: '#0284c7' }}>
          <Droplet size={24} />
        </div>
        <div className="metric-info">
          <div className="metric-label">Water Usage Today</div>
          <div className="metric-value">
            {summary.total_water_today_liters?.toLocaleString() || '0'} <span style={{ fontSize: '1rem', fontWeight: 500, color: 'var(--text-muted)' }}>L</span>
          </div>
          <div className="metric-sub">Aggregated across campus pipes</div>
        </div>
      </div>

      {/* 2. Active Sensors */}
      <div className="metric-card">
        <div className="metric-icon-box" style={{ background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' }}>
          <Radio size={24} />
        </div>
        <div className="metric-info">
          <div className="metric-label">Active Sensors</div>
          <div className="metric-value">
            {summary.active_sensors_count || 7} <span style={{ fontSize: '1rem', fontWeight: 500, color: 'var(--text-muted)' }}>/ 7</span>
          </div>
          <div className="metric-sub">{summary.monitored_zones_count || 7} Institutional Zones</div>
        </div>
      </div>

      {/* 3. Active Alerts */}
      <div className={`metric-card ${hasAlerts ? 'alert-active' : ''}`}>
        <div
          className="metric-icon-box"
          style={{
            background: hasAlerts ? 'rgba(239, 68, 68, 0.2)' : 'rgba(16, 185, 129, 0.12)',
            color: hasAlerts ? '#ef4444' : '#10b981'
          }}
        >
          {hasAlerts ? <AlertTriangle size={24} /> : <ShieldCheck size={24} />}
        </div>
        <div className="metric-info">
          <div className="metric-label">Active Alerts</div>
          <div className="metric-value" style={{ color: hasAlerts ? '#ef4444' : '#ffffff' }}>
            {summary.active_alerts_count || 0}
          </div>
          <div className="metric-sub">
            {hasAlerts ? (
              <span style={{ color: '#f87171' }}>
                <span className="pulse-indicator pulse-red" /> Maintenance required
              </span>
            ) : (
              'All flow baselines normal'
            )}
          </div>
        </div>
      </div>

      {/* 4. Highest Risk Probable Zone */}
      <div className={`metric-card ${(isSevere || isPossible) ? 'alert-active' : ''}`}>
        <div
          className="metric-icon-box"
          style={{
            background: (isSevere || isPossible) ? 'rgba(249, 115, 22, 0.2)' : 'rgba(59, 130, 246, 0.15)',
            color: (isSevere || isPossible) ? '#f97316' : '#3b82f6'
          }}
        >
          <MapPin size={24} />
        </div>
        <div className="metric-info">
          <div className="metric-label">Probable Affected Zone</div>
          <div style={{ fontSize: '1.05rem', fontWeight: 700, color: '#ffffff', marginTop: '2px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
            {summary.highest_risk_zone || 'All Zones Nominal'}
          </div>
          <div style={{ marginTop: '4px' }}>
            <span className={getStatusBadgeClass(summary.highest_risk_severity)}>
              {summary.highest_risk_severity} (Score: {summary.highest_risk_score?.toFixed(0)})
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

