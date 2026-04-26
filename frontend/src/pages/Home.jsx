import React, { useEffect, useState } from 'react';
import { Activity, Server, BrainCircuit, Bot } from 'lucide-react';

export default function HomePage() {
  const [healthStatus, setHealthStatus] = useState('Checking...');
  const [models, setModels] = useState({
      yolo: 'Checking...',
      unet: 'Checking...',
      medgemma: 'Checking...'
  });

  useEffect(() => {
    // Check API health
    fetch('http://localhost:8000/api/health')
      .then(res => res.json())
      .then(data => {
        setHealthStatus(data.status);
        setModels({
            yolo: data.yolo_loaded ? 'Online' : 'Offline',
            unet: data.unet_loaded ? 'Online' : 'Offline',
            medgemma: data.medgemma_loaded ? 'Online' : 'Offline'
        });
      })
      .catch(() => {
        setHealthStatus('Offline');
        setModels({ yolo: 'Offline', unet: 'Offline', medgemma: 'Offline' });
      });
  }, []);

  return (
    <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
      <div className="glass-card" style={{ padding: '3rem 2rem', textAlign: 'center', marginBottom: '2rem' }}>
        <h1 className="hero-title">NeuroPrecision AI</h1>
        <p className="hero-subtitle">YOLOv26-seg · Medical MRI Analysis · Real-Time Segmentation</p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.5rem' }}>
        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '1.5rem' }}>
          <div style={{ background: 'rgba(56, 189, 248, 0.1)', padding: '1rem', borderRadius: '50%', color: 'var(--accent-blue)' }}>
            <Activity size={32} />
          </div>
          <div>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem', fontWeight: 600, textTransform: 'uppercase' }}>API Health</p>
            <h3 style={{ fontSize: '1.5rem', fontWeight: 700, margin: 0, color: healthStatus.includes('Offline') ? 'var(--danger)' : 'var(--success)' }}>
              {healthStatus}
            </h3>
          </div>
        </div>

        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '1.5rem' }}>
          <div style={{ background: 'rgba(168, 85, 247, 0.1)', padding: '1rem', borderRadius: '50%', color: 'var(--accent-purple)' }}>
            <Server size={32} />
          </div>
          <div>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem', fontWeight: 600, textTransform: 'uppercase' }}>YOLOv26</p>
            <h3 style={{ fontSize: '1.5rem', fontWeight: 700, margin: 0, color: models.yolo === 'Offline' ? 'var(--danger)' : 'var(--success)' }}>
              {models.yolo}
            </h3>
          </div>
        </div>
        
        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '1.5rem' }}>
          <div style={{ background: 'rgba(34, 197, 94, 0.1)', padding: '1rem', borderRadius: '50%', color: 'var(--success)' }}>
            <BrainCircuit size={32} />
          </div>
          <div>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem', fontWeight: 600, textTransform: 'uppercase' }}>UNET Core</p>
            <h3 style={{ fontSize: '1.5rem', fontWeight: 700, margin: 0, color: models.unet === 'Offline' ? 'var(--danger)' : 'var(--success)' }}>
              {models.unet}
            </h3>
          </div>
        </div>
        
        <div className="glass-card" style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '1.5rem' }}>
          <div style={{ 
            background: models.medgemma === 'Offline' ? 'rgba(239, 68, 68, 0.1)' : 'rgba(245, 158, 11, 0.1)', 
            padding: '1rem', 
            borderRadius: '50%', 
            color: models.medgemma === 'Offline' ? 'var(--danger)' : '#f59e0b' 
          }}>
            <Bot size={32} />
          </div>
          <div>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem', fontWeight: 600, textTransform: 'uppercase' }}>MedGemma LLM</p>
            <h3 style={{ fontSize: '1.5rem', fontWeight: 700, margin: 0, color: models.medgemma === 'Offline' ? 'var(--danger)' : '#f59e0b' }}>
              {models.medgemma}
            </h3>
          </div>
        </div>
      </div>
    </div>
  );
}
