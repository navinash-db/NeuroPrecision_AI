import React, { useState, useEffect } from 'react';
import api from '../api/axios';
import { Activity, Users, FileImage, ShieldAlert, BarChart3, Loader } from 'lucide-react';

export default function ReportsPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await api.get('/api/stats');
        setStats(res.data.stats);
      } catch (err) {
        console.error("Failed to fetch analytics:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, []);

  if (loading) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '60vh' }}>
        <Loader className="spinner" size={48} color="var(--accent-primary)" style={{ marginBottom: '1rem' }} />
        <h3 style={{ color: 'var(--text-muted)' }}>Loading Analytics...</h3>
        <style>{`
          .spinner { animation: spin 2s linear infinite; }
          @keyframes spin { 100% { transform: rotate(360deg); } }
        `}</style>
      </div>
    );
  }

  return (
    <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
      <h2 style={{ fontSize: '2rem', marginBottom: '2rem', borderBottom: '1px solid var(--glass-border)', paddingBottom: '1rem' }}>
        Analytics Dashboard
      </h2>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '1.5rem', marginBottom: '3rem' }}>
        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '1.5rem', padding: '2rem' }}>
          <div style={{ width: '60px', height: '60px', borderRadius: '50%', background: 'rgba(56, 189, 248, 0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Users size={32} color="#38bdf8" />
          </div>
          <div>
            <h3 style={{ fontSize: '2.5rem', margin: 0 }}>{stats?.total_patients || 0}</h3>
            <p style={{ color: 'var(--text-muted)', margin: 0, textTransform: 'uppercase', fontSize: '0.85rem', letterSpacing: '1px' }}>Total Patients</p>
          </div>
        </div>

        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '1.5rem', padding: '2rem' }}>
          <div style={{ width: '60px', height: '60px', borderRadius: '50%', background: 'rgba(168, 85, 247, 0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <FileImage size={32} color="#a855f7" />
          </div>
          <div>
            <h3 style={{ fontSize: '2.5rem', margin: 0 }}>{stats?.total_scans || 0}</h3>
            <p style={{ color: 'var(--text-muted)', margin: 0, textTransform: 'uppercase', fontSize: '0.85rem', letterSpacing: '1px' }}>MRI Scans Processed</p>
          </div>
        </div>

        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '1.5rem', padding: '2rem', border: '1px solid rgba(239, 68, 68, 0.3)' }}>
          <div style={{ width: '60px', height: '60px', borderRadius: '50%', background: 'rgba(239, 68, 68, 0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <ShieldAlert size={32} color="#ef4444" />
          </div>
          <div>
            <h3 style={{ fontSize: '2.5rem', margin: 0, color: '#ef4444' }}>{stats?.total_tumors || 0}</h3>
            <p style={{ color: 'var(--text-muted)', margin: 0, textTransform: 'uppercase', fontSize: '0.85rem', letterSpacing: '1px' }}>Tumors Detected</p>
          </div>
        </div>
      </div>

      {/* Basic Data Table View */}
      <div className="glass-card" style={{ padding: '2rem' }}>
        <h3 style={{ margin: '0 0 1.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Activity size={24} color="var(--accent-blue)" /> Recent Pipeline Activity
        </h3>
        
        {stats?.recent_scans?.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--glass-border)', color: 'var(--text-muted)' }}>
                  <th style={{ padding: '1rem 0' }}>Timestamp</th>
                  <th style={{ padding: '1rem 0' }}>Patient ID</th>
                  <th style={{ padding: '1rem 0' }}>Scan ID</th>
                  <th style={{ padding: '1rem 0' }}>Tumors Found</th>
                </tr>
              </thead>
              <tbody>
                {stats.recent_scans.map((scan, idx) => (
                  <tr key={idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                    <td style={{ padding: '1rem 0' }}>{new Date(scan.date).toLocaleString()}</td>
                    <td style={{ padding: '1rem 0', fontWeight: 500 }}>{scan.patient_id}</td>
                    <td style={{ padding: '1rem 0', color: 'var(--text-muted)', fontSize: '0.9rem' }}>{scan.scan_id}</td>
                    <td style={{ padding: '1rem 0' }}>
                      {scan.tumors > 0 ? (
                        <span style={{ color: '#ef4444', fontWeight: 600 }}>{scan.tumors} Lesion(s)</span>
                      ) : (
                        <span style={{ color: '#22c55e', fontWeight: 600 }}>Clear</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '2rem 0' }}>No recent activity to display.</p>
        )}
      </div>

    </div>
  );
}
