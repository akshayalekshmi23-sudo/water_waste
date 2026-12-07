import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine
} from 'recharts';
import { ShieldAlert } from 'lucide-react';

export default function AnomalyChart({ data }) {
  const zoneComparison = data?.zone_comparison || [];

  return (
    <div className="card" style={{ height: '360px' }}>
      <div className="card-header">
        <div className="card-title">
          <ShieldAlert size={18} color="#f59e0b" />
          <span>Zone Behavioral Analysis: Flow vs Baseline & Anomaly Score</span>
        </div>
        <div style={{ display: 'flex', gap: '10px', fontSize: '0.72rem' }}>
          <span style={{ color: '#f59e0b' }}>● Watch: 31</span>
          <span style={{ color: '#f97316' }}>● Possible Leak: 56</span>
          <span style={{ color: '#ef4444' }}>● Severe: 76</span>
        </div>
      </div>

      <div style={{ flex: 1, width: '100%', minHeight: 0 }}>
        {zoneComparison.length === 0 ? (
          <div style={{ display: 'flex', height: '100%', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
            Calculating zone baselines...
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={zoneComparison}
              margin={{ top: 10, right: 20, left: 0, bottom: 25 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis
                dataKey="zone_name"
                stroke="#64748b"
                fontSize={10}
                interval={0}
                angle={-18}
                textAnchor="end"
              />
              <YAxis
                yAxisId="left"
                stroke="#64748b"
                fontSize={11}
                unit=" L/m"
              />
              <YAxis
                yAxisId="right"
                orientation="right"
                stroke="#f97316"
                fontSize={11}
                domain={[0, 100]}
                unit=" pts"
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
                wrapperStyle={{ fontSize: '0.75rem', paddingTop: '10px' }}
              />
              <ReferenceLine yAxisId="right" y={56} stroke="#f97316" strokeDasharray="3 3" label={{ value: 'Possible Leak (56)', fill: '#f97316', fontSize: 10 }} />
              <ReferenceLine yAxisId="right" y={76} stroke="#ef4444" strokeDasharray="3 3" label={{ value: 'Severe (76)', fill: '#ef4444', fontSize: 10 }} />

              <Bar yAxisId="left" dataKey="current_flow" name="Current Flow (LPM)" fill="#0284c7" radius={[4, 4, 0, 0]} />
              <Bar yAxisId="left" dataKey="baseline_mean" name="Expected Baseline (LPM)" fill="#475569" radius={[4, 4, 0, 0]} />
              <Bar yAxisId="right" dataKey="anomaly_score" name="Anomaly Score (0-100)" fill="#f97316" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}

