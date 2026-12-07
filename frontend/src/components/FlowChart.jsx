import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import { Activity } from 'lucide-react';

const SENSOR_COLORS = {
  S001: '#38bdf8', // Hostel A GF - Sky
  S002: '#f43f5e', // Hostel A 1F - Rose (Demo Leak target)
  S003: '#818cf8', // Hostel A 2F - Indigo
  S004: '#a855f7', // Hostel B - Purple
  S005: '#eab308', // Laboratory - Amber
  S006: '#10b981', // Academic - Emerald
  S007: '#f97316'  // Canteen - Orange
};

const SENSOR_LABELS = {
  S001: 'Hostel A GF',
  S002: 'Hostel A 1F (Demo Target)',
  S003: 'Hostel A 2F',
  S004: 'Hostel B',
  S005: 'Laboratory',
  S006: 'Academic Block',
  S007: 'Canteen'
};

export default function FlowChart({ data }) {
  const timeseries = data?.flow_timeseries || [];

  return (
    <div className="card" style={{ height: '360px' }}>
      <div className="card-header">
        <div className="card-title">
          <Activity size={18} color="#38bdf8" />
          <span>Live Flow Telemetry (Liters / Minute)</span>
        </div>
        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          Updated every simulation tick
        </span>
      </div>

      <div style={{ flex: 1, width: '100%', minHeight: 0 }}>
        {timeseries.length === 0 ? (
          <div style={{ display: 'flex', height: '100%', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
            Waiting for simulation stream telemetry...
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={timeseries} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="time" stroke="#64748b" fontSize={11} />
              <YAxis
                stroke="#64748b"
                fontSize={11}
                unit=" L/m"
                domain={[0, 'auto']}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  fontSize: '0.75rem'
                }}
              />
              <Legend
                formatter={(val) => SENSOR_LABELS[val] || val}
                wrapperStyle={{ fontSize: '0.75rem', paddingTop: '6px' }}
              />
              {Object.keys(SENSOR_COLORS).map((sCode) => (
                <Line
                  key={sCode}
                  type="monotone"
                  dataKey={sCode}
                  stroke={SENSOR_COLORS[sCode]}
                  strokeWidth={sCode === 'S002' ? 2.5 : 1.5}
                  dot={false}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}

