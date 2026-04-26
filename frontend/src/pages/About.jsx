import { Award, Brain, Code, Cpu, Database, Shield, Terminal, Users, Zap } from 'lucide-react';

export default function AboutPage() {
  const team = [
    "Navinash DB",
    "Nowfal S",
    "Prasanna Venkatesh K"
  ];

  const technologies = [
    { name: "YOLOv26", type: "Detection Core", desc: "State-of-the-art instance segmentation for MRI tumor detection.", icon: <Brain className="text-blue-400" size={24} /> },
    { name: "UNet", type: "Segmentation", desc: "Secondary validation layer for high-precision tumor boundary delineation.", icon: <Award className="text-green-400" size={24} /> },
    { name: "MedGemma-4b-it", type: "Intelligence", desc: "Clinical LLM for generating professional diagnostic summaries.", icon: <Zap className="text-yellow-400" size={24} /> },
    { name: "FastAPI", type: "Backend", desc: "High-performance asynchronous Python framework for API management.", icon: <Cpu className="text-purple-400" size={24} /> },
    { name: "React.js", type: "Frontend", desc: "Modern component-based UI for high-responsiveness dashboard.", icon: <Code className="text-blue-500" size={24} /> },
    { name: "AES-256", type: "Security", desc: "Payload encryption pipeline for medical data privacy.", icon: <Shield className="text-green-400" size={24} /> },
    { name: "SQLite", type: "Storage", desc: "Robust local database for persistent patient and scan history.", icon: <Database className="text-indigo-400" size={24} /> }
  ];

  return (
    <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
      <h2 style={{ fontSize: '2rem', marginBottom: '2rem', borderBottom: '1px solid var(--glass-border)', paddingBottom: '1rem' }}>
        About NeuroPrecision AI
      </h2>

      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '2rem' }}>

        {/* Left Column: Project Overview */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>

          <div className="glass-card">
            <p className="section-label"><Award size={16} /> Technical Abstract</p>
            <p style={{ lineHeight: '1.7', color: 'var(--text-main)', fontSize: '1.1rem' }}>
              <strong>NeuroPrecision AI</strong> is a comprehensive medical diagnostic platform developed as a Final Year academic project.
              The system leverages advanced computer vision and large language models to assist radiologists in identifying,
              segmenting, and interpreting brain tumors from MRI scans. By integrating <strong>YOLOv26</strong>
              with <strong>UNet-based segmentation</strong> and clinical interpretation through <strong>MedGemma</strong>, it bridges the gap between raw imaging data
              and actionable clinical insight.
            </p>
          </div>

          <div className="glass-card">
            <p className="section-label"><Terminal size={16} /> System Architecture</p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '1.5rem' }}>
              {technologies.map((tech, index) => (
                <div key={index} style={{
                  background: 'rgba(255,255,255,0.03)',
                  padding: '1.5rem',
                  borderRadius: '12px',
                  border: '1px solid var(--glass-border)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '0.5rem'
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.5rem' }}>
                    {tech.icon}
                    <h4 style={{ margin: 0, fontSize: '1.1rem' }}>{tech.name}</h4>
                  </div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 800 }}>{tech.type}</span>
                  <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: 0 }}>{tech.desc}</p>
                </div>
              ))}
          </div>
        </div>
      </div>

        {/* Right Column: Information & Credits */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
          <div className="glass-card" style={{ border: '1px solid var(--accent-primary)', background: 'rgba(102, 126, 234, 0.05)' }}>
            <p className="section-label" style={{ color: 'var(--accent-primary)' }}><Users size={16} /> Project Team</p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {team.map((name, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                  <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--accent-primary)' }} />
                  <span style={{ fontWeight: 600, fontSize: '1.1rem' }}>{name}</span>
                </div>
              ))}
            </div>
            <div style={{ marginTop: '2rem', paddingTop: '1.5rem', borderTop: '1px solid var(--glass-border)' }}>
              <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', margin: 0 }}>
                Submitted as a <strong>Final Year Project</strong> for the completion of Bachelor's degree.
              </p>
              <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>
                Academic Year: 2022-2026
              </p>
            </div>
          </div>

          <div className="glass-card">
            <p className="section-label"><Shield size={16} /> Security Framework</p>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.95rem', lineHeight: '1.6' }}>
              To ensure HIPAA-compliant data handling, NeuroPrecision implements an <strong>Active Defense Layer</strong>.
              This includes end-to-end payload encryption using AES-256-CBC, preventing identifiable patient data from
              appearing in browser inspection tools, and recursive debugger traps to prevent unauthorized code manipulation.
            </p>
          </div>

          <div className="glass-card" style={{ textAlign: 'center' }}>
            <p className="section-label"> For Research Only</p>
            <p style={{ color: 'var(--danger)', fontSize: '0.8rem', fontWeight: 600 }}>
              WARNING: This system is intended for research and educational purposes only. Diagnostic results must be verified by a board-certified radiologist.
            </p>
          </div>
        </div>

      </div>
    </div>
  );
}
