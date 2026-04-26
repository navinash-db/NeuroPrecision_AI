import React, { useState, useEffect } from 'react';
import api from '../api/axios';
import { Search, User, FileText, Calendar, LayoutGrid, Phone, ChevronDown, ChevronUp } from 'lucide-react';

export default function PatientSearchPage() {
  const [patients, setPatients] = useState([]);
  const [filteredPatients, setFilteredPatients] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  
  // To hold the scan history mapped by patient_id
  const [historyData, setHistoryData] = useState({});
  const [expandedPatient, setExpandedPatient] = useState(null);

  useEffect(() => {
    fetchPatients();
  }, []);

  const fetchPatients = async () => {
    try {
      setLoading(true);
      const res = await api.get('/api/patients');
      if (res.data && res.data.patients) {
        setPatients(res.data.patients);
        setFilteredPatients(res.data.patients);
      }
    } catch (err) {
      console.error("Failed to fetch patients:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    const query = e.target.value.toLowerCase();
    const trimmedQuery = query.trim();
    setSearchQuery(query);
    
    if (!trimmedQuery) {
      setFilteredPatients(patients);
      return;
    }
    
    const filtered = patients.filter(p => 
      p.patient_name?.toLowerCase().includes(trimmedQuery) ||
      p.patient_id?.toLowerCase().includes(trimmedQuery) ||
      p.patient_mobile?.includes(trimmedQuery)
    );
    setFilteredPatients(filtered);
  };

  const toggleExpand = async (patientId) => {
    if (expandedPatient === patientId) {
      setExpandedPatient(null);
      return;
    }
    
    setExpandedPatient(patientId);
    
    // Fetch History if not already fetched
    if (!historyData[patientId]) {
      try {
        const res = await api.get(`/api/patients/${patientId}`);
        if (res.data && res.data.history) {
          setHistoryData(prev => ({
            ...prev,
            [patientId]: res.data.history
          }));
        }
      } catch (err) {
        console.error("Failed to fetch history:", err);
      }
    }
  };

  return (
    <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
      <h2 style={{ fontSize: '2rem', marginBottom: '2rem', borderBottom: '1px solid var(--glass-border)', paddingBottom: '1rem' }}>
        Patient Search
      </h2>

      {/* Search Bar */}
      <div className="glass-card" style={{ marginBottom: '2rem', display: 'flex', alignItems: 'center', gap: '1rem' }}>
        <Search size={24} color="var(--text-muted)" />
        <input 
          type="text" 
          placeholder="Search by Patient Name, ID, or Mobile..." 
          className="input-field" 
          style={{ border: 'none', background: 'transparent', flex: 1, fontSize: '1.1rem', padding: '0.5rem' }}
          value={searchQuery}
          onChange={handleSearch}
        />
      </div>

      {/* Results Grid */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        {loading ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>Loading patients...</div>
        ) : filteredPatients.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)', background: 'rgba(255,255,255,0.02)', borderRadius: '12px', border: '1px dashed var(--glass-border)' }}>
            {searchQuery ? `No results found for "${searchQuery}"` : "Diagnostic database is empty or no searches performed."}
          </div>
        ) : (
          filteredPatients.map(patient => (
            <div key={patient.patient_id} className="glass-card" style={{ padding: 0, overflow: 'hidden', border: expandedPatient === patient.patient_id ? '1px solid var(--accent-primary)' : '1px solid var(--glass-border)' }}>
              
              {/* Patient Header */}
              <div 
                style={{ 
                  display: 'flex', justifyContent: 'space-between', alignItems: 'center', 
                  padding: '1.5rem', cursor: 'pointer', background: expandedPatient === patient.patient_id ? 'rgba(102, 126, 234, 0.1)' : 'transparent',
                  transition: 'background 0.2s'
                }}
                onClick={() => toggleExpand(patient.patient_id)}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
                  <div style={{ width: '48px', height: '48px', borderRadius: '50%', background: 'rgba(255,255,255,0.05)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                    <User size={24} color="var(--accent-blue)" />
                  </div>
                  <div>
                    <h3 style={{ margin: 0, fontSize: '1.2rem' }}>{patient.patient_name}</h3>
                    <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.2rem' }}>
                      <span>ID: {patient.patient_id}</span> • 
                      <span><Phone size={12} style={{display:'inline'}}/> {patient.patient_mobile}</span> • 
                      <span>Registered: {new Date(patient.created_at).toLocaleDateString()}</span>
                    </p>
                  </div>
                </div>
                <div>
                  {expandedPatient === patient.patient_id ? <ChevronUp size={24} color="var(--accent-blue)" /> : <ChevronDown size={24} color="var(--text-muted)" />}
                </div>
              </div>

              {/* Patient Scan History Accordion */}
              {expandedPatient === patient.patient_id && (
                <div style={{ padding: '0 1.5rem 1.5rem 1.5rem', borderTop: '1px solid var(--glass-border)', background: 'rgba(0,0,0,0.2)' }}>
                  <h4 style={{ margin: '1.5rem 0 1rem 0' }}>MRI Scan History</h4>
                  
                  {!historyData[patient.patient_id] ? (
                    <div style={{ padding: '1rem', color: 'var(--text-muted)', textAlign: 'center' }}>Fetching history...</div>
                  ) : historyData[patient.patient_id].length === 0 ? (
                    <div style={{ padding: '1rem', color: 'var(--text-muted)', textAlign: 'center' }}>No scans found for this patient.</div>
                  ) : (
                    <div style={{ display: 'grid', gridTemplateColumns: 'minmax(300px, 1fr)', gap: '1rem' }}>
                      {historyData[patient.patient_id].map(scan => (
                        <div key={scan.scan_id} style={{ 
                          background: 'rgba(255,255,255,0.03)', border: '1px solid var(--glass-border)', borderRadius: '8px', padding: '1rem',
                          display: 'flex', justifyContent: 'space-between', alignItems: 'center'
                        }}>
                          <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                              <Calendar size={16} color="var(--accent-purple)" />
                              <strong style={{ fontSize: '0.95rem' }}>{new Date(scan.scan_date).toLocaleString()}</strong>
                            </div>
                            <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', display: 'flex', gap: '1rem' }}>
                              <span><strong style={{color: scan.num_detections > 0 ? 'var(--danger)' : 'var(--success)'}}>{scan.num_detections} Tumors</strong></span>
                              <span>Conf: {(scan.confidence * 100).toFixed(1)}%</span>
                              {scan.tumor_types && <span>Types: {scan.tumor_types}</span>}
                            </div>
                          </div>
                          
                          {/* We only have a backend endpoint locally via FastApi or static mount */}
                          {scan.pdf_filename && (
                            <a 
                              href={`http://localhost:8000/api/reports/${scan.pdf_filename}`} 
                              target="_blank" 
                              rel="noreferrer"
                              className="btn-primary" 
                              style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', padding: '0.5rem 1rem', fontSize: '0.85rem', textDecoration: 'none' }}
                            >
                              <FileText size={16} /> Open PDF
                            </a>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

            </div>
          ))
        )}
      </div>
    </div>
  );
}
