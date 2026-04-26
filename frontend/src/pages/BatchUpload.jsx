import React, { useState } from 'react';
import api from '../api/axios';
import { UploadCloud, FileText, CheckCircle, XCircle, Loader, Play } from 'lucide-react';

export default function BatchUploadPage() {
  const [files, setFiles] = useState([]);
  const [processing, setProcessing] = useState(false);
  const [results, setResults] = useState([]);
  const [currentFileIdx, setCurrentFileIdx] = useState(0);
  const [expandedIdx, setExpandedIdx] = useState(null);
  const [zoomedImage, setZoomedImage] = useState(null);
  const [reportFile, setReportFile] = useState(null);
  const [reportPreviewName, setReportPreviewName] = useState(null);
  const [batchPdfUrl, setBatchPdfUrl] = useState(null);

  // Global Patient Form State
  const [formData, setFormData] = useState({
    patient_name: '',
    dob: '',
    mobile: '',
    parent_name: ''
  });

  const handleInputChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleReportChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setReportFile(selectedFile);
      setReportPreviewName(selectedFile.name);
    }
  };


  const ImageCard = ({ src, alt, label, color }) => (
    <div style={{ position: 'relative' }} className="image-card">
      <div style={{ 
        border: '1px solid var(--glass-border)', borderRadius: '8px', overflow: 'hidden',
        position: 'relative', backgroundColor: 'rgba(0,0,0,0.2)', cursor: 'pointer'
      }} onClick={(e) => { e.stopPropagation(); setZoomedImage({src, alt}); }}>
        <img src={src} alt={alt} style={{ width: '100%', display: 'block' }} />
        <div className="zoom-overlay" style={{
          position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.4)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: 0, transition: 'opacity 0.2s', color: 'white'
        }}>
          Expand
        </div>
      </div>
      <p style={{ textAlign: 'center', fontSize: '0.8rem', color: color, marginTop: '0.5rem', fontWeight: 500 }}>{label}</p>
    </div>
  );

  const handleFileChange = (e) => {
    const selectedFiles = Array.from(e.target.files);
    if (selectedFiles.length > 0) {
      setFiles(selectedFiles);
      setResults(selectedFiles.map(file => ({
        file: file,
        name: file.name,
        status: 'pending', // 'pending', 'processing', 'done', 'error'
        metrics: null,
        error: null
      })));
      setCurrentFileIdx(0);
    }
  };

  const processBatch = async () => {
    if (files.length === 0) return;
    
    setProcessing(true);
    
    // Set all to processing
    let newResults = [...results];
    for (let i = 0; i < files.length; i++) {
        newResults[i].status = 'processing';
    }
    setResults([...newResults]);
    
    const submitData = new FormData();
    for (let i = 0; i < files.length; i++) {
        submitData.append('files', files[i]);
    }

    if (reportFile) {
      submitData.append('medical_report', reportFile);
    }

    submitData.append('patient_name', formData.patient_name.trim());
    submitData.append('dob', formData.dob.trim());
    submitData.append('mobile', formData.mobile.trim());
    submitData.append('parent_name', formData.parent_name.trim());
    
    try {
      const response = await api.post('/api/batch_analyze', submitData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      const batchRes = response.data.results;
      setBatchPdfUrl(response.data.pdf_url);
      
      for (let i = 0; i < batchRes.length; i++) {
          newResults[i].status = 'done';
          newResults[i].metrics = batchRes[i].metrics;
          newResults[i].images = batchRes[i].images;
          newResults[i].pdf_url = batchRes[i].pdf_url;
      }
      
    } catch (err) {
      for (let i = 0; i < newResults.length; i++) {
          newResults[i].status = 'error';
          newResults[i].error = err.response?.data?.detail || "An error occurred during batch processing";
      }
    }
    
    setResults([...newResults]);
    setProcessing(false);
  };

  const getStatusIcon = (status) => {
    switch(status) {
      case 'pending': return <div style={{width: 20, height: 20, borderRadius: '50%', border: '2px solid var(--text-muted)'}} />;
      case 'processing': return <Loader className="spinner" size={20} color="var(--accent-primary)" />;
      case 'done': return <CheckCircle size={20} color="var(--success)" />;
      case 'error': return <XCircle size={20} color="var(--danger)" />;
      default: return null;
    }
  };

  const progressPercent = files.length > 0 ? (results.filter(r => r.status === 'done' || r.status === 'error').length / files.length) * 100 : 0;

  return (
    <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
      
      {/* ZOOM MODAL */}
      {zoomedImage && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, backgroundColor: 'rgba(0,0,0,0.9)', zIndex: 100000,
          display: 'flex', alignItems: 'center', justifyContent: 'center', animation: 'fadeIn 0.2s'
        }} onClick={() => setZoomedImage(null)}>
          <button style={{ position: 'absolute', top: '2rem', right: '2rem', background: 'rgba(255,255,255,0.1)', border: 'none', color: 'white', width: '40px', height: '40px', borderRadius: '50%', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <XCircle size={24} />
          </button>
          <img src={zoomedImage.src} alt={zoomedImage.alt} style={{ maxWidth: '90%', maxHeight: '90%', borderRadius: '8px', boxShadow: '0 0 30px rgba(0,0,0,0.5)' }} />
          <p style={{ position: 'absolute', bottom: '2rem', color: 'white', fontSize: '1.2rem', fontWeight: 600 }}>{zoomedImage.alt}</p>
        </div>
      )}

      <h2 style={{ fontSize: '2rem', marginBottom: '2rem', borderBottom: '1px solid var(--glass-border)', paddingBottom: '1rem' }}>
        Batch MRI Analysis
      </h2>

      <div className="glass-card" style={{ marginBottom: '2rem' }}>
        <p className="section-label"> Global Patient Assignment</p>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '1.5rem' }}>
          Details entered below will be automatically assigned to ALL uploaded scans in this batch.
        </p>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginBottom: '1rem' }}>
          <div className="form-group">
            <label>Patient Name *</label>
            <input type="text" name="patient_name" className="input-field" required value={formData.patient_name} onChange={handleInputChange} disabled={processing} />
          </div>
          <div className="form-group">
            <label>Date of Birth *</label>
            <input type="date" name="dob" className="input-field" required value={formData.dob} onChange={handleInputChange} disabled={processing} />
          </div>
          <div className="form-group">
            <label>Mobile Number *</label>
            <input type="tel" name="mobile" className="input-field" required pattern="[0-9]{10}" placeholder="10 digits" value={formData.mobile} onChange={handleInputChange} disabled={processing} />
          </div>
          <div className="form-group">
            <label>Parent/Guardian Name *</label>
            <input type="text" name="parent_name" className="input-field" required value={formData.parent_name} onChange={handleInputChange} disabled={processing} />
          </div>
        </div>
      </div>

      <div className="glass-card" style={{ marginBottom: '2rem' }}>
        <p className="section-label"> Upload Scans & Reports</p>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
          
          <div style={{ 
            border: '2px dashed var(--accent-blue)', 
            borderRadius: '12px', 
            padding: '3rem', 
            textAlign: 'center',
            background: 'rgba(255,255,255,0.02)',
            cursor: processing ? 'not-allowed' : 'pointer',
            opacity: processing ? 0.5 : 1,
            transition: 'all 0.3s'
          }} onClick={() => !processing && document.getElementById('batchUpload').click()}>
            <input type="file" id="batchUpload" hidden multiple accept="image/*" onChange={handleFileChange} disabled={processing} />
            
            <UploadCloud size={48} style={{ color: 'var(--accent-blue)', marginBottom: '1rem' }} />
            <h3>Select multiple MRI scans</h3>
            <p style={{ color: 'var(--text-muted)' }}><small>PNG, JPG, JPEG (Required)</small></p>
          </div>

          <div style={{ 
            border: '2px dashed var(--accent-purple)', 
            borderRadius: '12px', 
            padding: '3rem', 
            textAlign: 'center',
            background: 'rgba(255,255,255,0.02)',
            cursor: processing ? 'not-allowed' : 'pointer',
            opacity: processing ? 0.5 : 1,
            transition: 'all 0.3s'
          }} onClick={() => !processing && document.getElementById('reportUpload').click()}>
            <input type="file" id="reportUpload" hidden accept=".pdf,.png,.jpg,.jpeg" onChange={handleReportChange} disabled={processing} />
            
            {reportPreviewName ? (
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                <FileText size={48} style={{ color: 'var(--accent-purple)', marginBottom: '1rem' }} />
                <h3 style={{ margin: 0, color: 'var(--text-primary)', wordBreak: 'break-all' }}>{reportPreviewName}</h3>
                <p style={{ color: 'var(--success)' }}><small>Attached Successfully</small></p>
              </div>
            ) : (
              <>
                <FileText size={48} style={{ color: 'var(--accent-purple)', marginBottom: '1rem' }} />
                <h3>Upload Medical Report</h3>
                <p style={{ color: 'var(--text-muted)' }}><small>PDF, PNG, JPG (Optional)</small></p>
              </>
            )}
          </div>
        </div>

        {files.length > 0 && !processing && results.every(r => r.status === 'pending') && (() => {
          const isComplete = formData.patient_name && formData.dob && formData.mobile && formData.parent_name;
          const isInvalid = !isComplete;
          
          return (
          <div style={{ marginTop: '1.5rem', display: 'flex', justifyContent: 'center' }}>
            <button 
                className="btn-primary" 
                onClick={processBatch} 
                style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', opacity: isInvalid ? 0.5 : 1 }} 
                disabled={isInvalid}>
              {isInvalid ? 'Please complete all patient fields...' : <><Play size={18} /> Start Batch Processing ({files.length} files)</>}
            </button>
          </div>
        )})()}
      </div>

      {files.length > 0 && (
        <div className="glass-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
            <div style={{ flex: 1 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                <p className="section-label" style={{ margin: 0 }}> Processing Queue</p>
                {processing && <span style={{ fontSize: '0.875rem', color: 'var(--accent-primary)' }}>Processing file {currentFileIdx + 1} of {files.length}...</span>}
              </div>
              <div style={{ width: '100%', height: '8px', background: 'var(--glass-bg)', borderRadius: '4px', overflow: 'hidden' }}>
                <div style={{ width: `${progressPercent}%`, height: '100%', background: 'linear-gradient(90deg, var(--accent-primary), var(--accent-purple))', transition: 'width 0.3s ease' }} />
              </div>
            </div>
            
            {!processing && batchPdfUrl && (
              <a href={`http://localhost:8000${batchPdfUrl}`} target="_blank" rel="noreferrer" 
                className="btn-primary" 
                style={{ 
                  marginLeft: '2rem', 
                  padding: '0.8rem 1.5rem', 
                  background: 'var(--accent-primary)', 
                  fontSize: '0.95rem', 
                  display: 'flex', 
                  alignItems: 'center', 
                  gap: '0.7rem',
                  boxShadow: '0 4px 15px rgba(102, 126, 234, 0.3)'
                }}
              >
                <FileText size={20} /> Download Master Batch Report
              </a>
            )}
          </div>

          {/* Master Batch MedGemma Summary Block */}
          {results.length > 0 && results[0]?.ai_tumor_summary && !processing && (
            <div style={{ marginBottom: '2rem', padding: '1.5rem', background: 'rgba(245, 158, 11, 0.05)', border: '1px solid rgba(245, 158, 11, 0.2)', borderRadius: '12px' }}>
              <h4 style={{ margin: '0 0 1rem 0', color: '#f59e0b', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                🤖 MedGemma AI Master Clinical Interpretation
              </h4>
              <p style={{ color: '#f59e0b', fontSize: '0.8rem', textTransform: 'uppercase', margin: '0 0 1rem 0', fontWeight: 'bold' }}>Based off scan with absolute highest peak confidence score</p>
              
              <div style={{ color: 'var(--text-muted)', fontSize: '0.95rem', lineHeight: '1.6', whiteSpace: 'pre-line', marginTop: '0.5rem' }}>
                {results[0].ai_tumor_summary}
              </div>
            </div>
          )}

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            {results.map((item, idx) => (
              <div key={idx} style={{ 
                background: item.status === 'processing' ? 'rgba(102, 126, 234, 0.1)' : 'rgba(255,255,255,0.03)', 
                border: item.status === 'processing' ? '1px solid var(--accent-primary)' : '1px solid var(--glass-border)',
                borderRadius: '8px',
                transition: 'all 0.2s',
                overflow: 'hidden'
              }}>
                <div 
                  style={{ display: 'flex', alignItems: 'center', gap: '1rem', padding: '1rem', cursor: item.status === 'done' ? 'pointer' : 'default' }}
                  onClick={() => { if(item.status === 'done') setExpandedIdx(expandedIdx === idx ? null : idx); }}
                >
                  {getStatusIcon(item.status)}
                  <div style={{ flex: 1, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 500 }}>{item.name}</span>
                    
                    {item.status === 'done' && (
                      <div style={{ display: 'flex', gap: '2rem', fontSize: '0.875rem' }}>
                        <span style={{ color: item.metrics.num_detections > 0 ? 'var(--danger)' : 'var(--success)' }}>
                          {item.metrics.num_detections} tumors
                        </span>
                        <span style={{ color: 'var(--text-muted)' }}>
                          Conf: {(item.metrics.confidence * 100).toFixed(1)}%
                        </span>
                        <span style={{ color: 'var(--text-muted)' }}>
                          Area: {item.metrics.area ? `${item.metrics.area.toLocaleString()} px` : '0 px'}
                        </span>
                        
                        {item.pdf_url && (
                          <a href={`http://localhost:8000${item.pdf_url}`} target="_blank" rel="noreferrer" 
                            style={{ 
                              color: 'var(--accent-primary)', 
                              textDecoration: 'none', 
                              display: 'flex', 
                              alignItems: 'center', 
                              gap: '0.3rem', 
                              fontWeight: 600,
                              background: 'rgba(102, 126, 234, 0.1)',
                              padding: '0.2rem 0.6rem',
                              borderRadius: '4px'
                            }} 
                            onClick={(e) => e.stopPropagation()}
                          >
                            <FileText size={14} /> View Report
                          </a>
                        )}

                        <span style={{ color: 'var(--accent-blue)' }}>
                          {expandedIdx === idx ? '▲ Hide' : '▼ View'}
                        </span>
                      </div>
                    )}

                    {item.status === 'error' && (
                      <span style={{ color: 'var(--danger)', fontSize: '0.875rem' }}>{item.error}</span>
                    )}
                  </div>
                </div>
                
                {/* Expanded Details Section */}
                {expandedIdx === idx && item.status === 'done' && (
                  <div style={{ padding: '1.5rem', borderTop: '1px solid var(--glass-border)', background: 'rgba(0,0,0,0.2)' }}>
                    <h4 style={{ marginBottom: '1rem', marginTop: 0 }}>Visualizations</h4>
                    {item.images.unet ? (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                          <ImageCard src={`http://localhost:8000${item.images.original}`} alt="Original MRI" label="Original MRI" color="var(--text-muted)" />
                          <ImageCard src={`http://localhost:8000${item.images.detection}`} alt="YOLO Detection" label="YOLO Detection" color="#38bdf8" />
                        </div>
                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
                          <ImageCard src={`http://localhost:8000${item.images.unet_mask}`} alt="UNET Mask" label="UNET Mask" color="#64748b" />
                          <ImageCard src={`http://localhost:8000${item.images.unet}`} alt="UNET Colored" label="UNET Colored" color="#ef4444" />
                          <ImageCard src={`http://localhost:8000${item.images.combined}`} alt="Combined View" label="Combined View" color="#a855f7" />
                        </div>
                      </div>
                    ) : (
                      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                        <ImageCard src={`http://localhost:8000${item.images.original}`} alt="Original MRI" label="Original MRI" color="var(--text-muted)" />
                        <ImageCard src={`http://localhost:8000${item.images.detection}`} alt="YOLO Detection" label="YOLO Detection" color="#38bdf8" />
                      </div>
                    )}
                  </div>
                )}

              </div>
            ))}
          </div>
        </div>
      )}
      
      <style>{`
        .spinner { animation: spin 2s linear infinite; }
        @keyframes spin { 100% { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}
