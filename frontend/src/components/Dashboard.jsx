import React, { useState, useEffect, useCallback } from 'react';
import {
  Play,
  Square,
  AlertTriangle,
  RefreshCw,
  Cpu,
  RotateCcw,
  Info,
  CheckCircle2,
  Droplets
} from 'lucide-react';
import { api } from '../api/api';
import ZoneCard from './ZoneCard';
import AlertPanel from './AlertPanel';
import FlowChart from './FlowChart';
import AnomalyChart from './AnomalyChart';
import ZoneTable from './ZoneTable';
import SystemStatus from './SystemStatus';
import HardwareModal from './HardwareModal';

export default function Dashboard() {
  const [summary, setSummary] = useState({
    total_water_today_liters: 0,
    active_sensors_count: 7,
    monitored_zones_count: 7,
    active_alerts_count: 0,
    highest_risk_zone: 'All Zones Nominal',
    highest_risk_score: 0.0,
    highest_risk_severity: 'NORMAL',
    current_system_status: 'NORMAL',
    last_updated: null
  });

  const [zoneStatuses, setZoneStatuses] = useState([]);
  const [chartData, setChartData] = useState({ flow_timeseries: [], zone_comparison: [] });
  const [alerts, setAlerts] = useState([]);
  const [health, setHealth] = useState({ status: 'connecting' });
  const [simStatus, setSimStatus] = useState({ is_running: false });
  const [modelStatus, setModelStatus] = useState({ is_trained: false });

  const [loadingAction, setLoadingAction] = useState(false);
  const [isHardwareModalOpen, setIsHardwareModalOpen] = useState(false);
  const [toastMessage, setToastMessage] = useState(null);

  const showToast = (msg, duration = 4000) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), duration);
  };

  // Central telemetry refresh function
  const refreshTelemetry = useCallback(async () => {
    try {
      const [sumRes, zonesRes, chartsRes, alertsRes, simRes, modRes, healthRes] =
        await Promise.all([
          api.getDashboardSummary(),
          api.getZoneStatuses(),
          api.getDashboardCharts(),
          api.getAlerts(false),
          api.getSimulationStatus(),
          api.getModelStatus(),
          api.getHealth()
        ]);

      setSummary(sumRes);
      setZoneStatuses(zonesRes);
      setChartData(chartsRes);
      setAlerts(alertsRes);
      setSimStatus(simRes);
      setModelStatus(modRes);
      setHealth(healthRes);
    } catch (err) {
      console.warn('Telemetry polling error:', err.message);
      setHealth({ status: 'error' });
    }
  }, []);

  // Poll telemetry every 2.5 seconds
  useEffect(() => {
    refreshTelemetry();
    const interval = setInterval(refreshTelemetry, 2500);
    return () => clearInterval(interval);
  }, [refreshTelemetry]);

  // Simulation handlers
  const handleStartSim = async () => {
    try {
      setLoadingAction(true);
      await api.startSimulation(2.0);
      showToast('Simulation started. Real-time telemetry streaming.');
      await refreshTelemetry();
    } catch (err) {
      showToast(`Error starting simulation: ${err.message}`);
    } finally {
      setLoadingAction(false);
    }
  };

  const handleStopSim = async () => {
    try {
      setLoadingAction(true);
      await api.stopSimulation();
      showToast('Simulation paused.');
      await refreshTelemetry();
    } catch (err) {
      showToast(`Error stopping simulation: ${err.message}`);
    } finally {
      setLoadingAction(false);
    }
  };

  const handleInjectLeak = async () => {
    try {
      setLoadingAction(true);
      // Controlled leak into Hostel A - First Floor (S002)
      await api.injectLeak('S002', 'SEVERE', 16.5);
      showToast('Controlled leak (+16.5 LPM) injected into Hostel A - First Floor.');
      await refreshTelemetry();
    } catch (err) {
      showToast(`Error injecting leak: ${err.message}`);
    } finally {
      setLoadingAction(false);
    }
  };

  const handleClearLeak = async () => {
    try {
      setLoadingAction(true);
      await api.clearLeak();
      showToast('Injected leak cleared. Flows returning to baseline.');
      await refreshTelemetry();
    } catch (err) {
      showToast(`Error clearing leak: ${err.message}`);
    } finally {
      setLoadingAction(false);
    }
  };

  const handleTrainModel = async () => {
    try {
      setLoadingAction(true);
      showToast('Retraining Isolation Forest model on campus dataset...');
      const res = await api.trainModel();
      showToast(`Model retrained successfully. Tested on ${res.dataset_records} records.`);
      await refreshTelemetry();
    } catch (err) {
      showToast(`Training failed: ${err.message}`);
    } finally {
      setLoadingAction(false);
    }
  };

  const handleAcknowledgeAlert = async (alertId) => {
    try {
      await api.acknowledgeAlert(alertId, 'ACKNOWLEDGED');
      await refreshTelemetry();
    } catch (err) {
      showToast(`Failed to acknowledge: ${err.message}`);
    }
  };

  const handleClearAllAlerts = async () => {
    try {
      await api.clearAllAlerts();
      showToast('All active alerts resolved.');
      await refreshTelemetry();
    } catch (err) {
      showToast(`Failed to clear: ${err.message}`);
    }
  };

  const isLeakInjected = Boolean(simStatus?.injected_leak);

  return (
    <div className="app-container">
      {/* Simulation Truthfulness Banner */}
      <div className="top-notice-banner">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span className="notice-tag">DEMO / PROTOTYPE</span>
          <span>SIMULATION MODE – SYNTHETIC SENSOR DATA (Campus Baseline & Anomaly Testing)</span>
        </div>
        <div style={{ fontSize: '0.74rem', textTransform: 'none', color: '#bae6fd' }}>
          Hardware Compatible: ESP32 + YF-S201 Ready
        </div>
      </div>

      {/* Main App Header */}
      <header className="app-header">
        <div className="brand-wrapper">
          <div className="brand-icon">
            <Droplets size={22} />
          </div>
          <div>
            <div className="brand-title">AquaGuard AI</div>
            <div className="brand-tagline">
              Intelligent Detection & Localization of Hidden Water Leakage in Institutional Campuses
            </div>
          </div>
        </div>

        <div className="header-actions">
          <SystemStatus
            health={health}
            simStatus={simStatus}
            modelStatus={modelStatus}
            lastUpdated={summary.last_updated}
          />
        </div>
      </header>

      {/* Interactive Simulation Control Toolbar */}
      <div className="control-bar">
        <div className="btn-group">
          {!simStatus.is_running ? (
            <button
              onClick={handleStartSim}
              disabled={loadingAction}
              className="btn btn-success"
            >
              <Play size={15} />
              Start Simulation
            </button>
          ) : (
            <button
              onClick={handleStopSim}
              disabled={loadingAction}
              className="btn btn-secondary"
            >
              <Square size={15} />
              Stop Simulation
            </button>
          )}

          {/* Key 2-Minute Demo Button */}
          {!isLeakInjected ? (
            <button
              onClick={handleInjectLeak}
              disabled={loadingAction}
              className="btn btn-danger"
              title="Demonstrates detection by injecting a continuous 16.5 LPM leak into Hostel A - First Floor"
            >
              <AlertTriangle size={15} />
              Generate Leakage Event (Hostel A - 1st Floor)
            </button>
          ) : (
            <button
              onClick={handleClearLeak}
              disabled={loadingAction}
              className="btn btn-warning"
            >
              <RotateCcw size={15} />
              Clear Injected Leak
            </button>
          )}

          <button
            onClick={handleTrainModel}
            disabled={loadingAction}
            className="btn btn-secondary"
          >
            <RefreshCw size={15} className={loadingAction ? 'spin' : ''} />
            Retrain Model
          </button>
        </div>

        <div className="btn-group">
          <button
            onClick={() => setIsHardwareModalOpen(true)}
            className="btn btn-secondary"
            style={{ borderColor: 'var(--accent-cyan)', color: 'var(--accent-cyan)' }}
          >
            <Cpu size={15} />
            ESP32 Hardware Guide
          </button>
        </div>
      </div>

      {/* In-app Toast Banner */}
      {toastMessage && (
        <div style={{
          background: '#0284c7',
          color: '#ffffff',
          padding: '8px 24px',
          fontSize: '0.82rem',
          fontWeight: 600,
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <Info size={16} />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Main Content Area */}
      <main className="dashboard-main">
        {/* KPI Metric Cards */}
        <ZoneCard summary={summary} />

        {/* Charts & Alerts Grid */}
        <div className="dashboard-grid-2col">
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
            <FlowChart data={chartData} />
            <AnomalyChart data={chartData} />
          </div>

          <div>
            <AlertPanel
              alerts={alerts}
              onAcknowledge={handleAcknowledgeAlert}
              onClearAll={handleClearAllAlerts}
            />
          </div>
        </div>

        {/* Zone Anomaly Status & Localization Matrix Table */}
        <ZoneTable zones={zoneStatuses} />
      </main>

      {/* Educational ESP32 Integration Modal */}
      <HardwareModal
        isOpen={isHardwareModalOpen}
        onClose={() => setIsHardwareModalOpen(false)}
      />
    </div>
  );
}

