import React, { useState } from 'react';
import api from '../api/axios';
import { UploadCloud, FileText, Send, Loader, Maximize2, X } from 'lucide-react';

export default function SingleUploadPage() {
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [reportFile, setReportFile] = useState(null);
  const [reportPreviewName, setReportPreviewName] = useState(null);
  const [formData, setFormData] = useState({
    patient_name: '',
    dob: '',
    mobile: '',
    parent_name: ''
  });
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);
  const [zoomedImage, setZoomedImage] = useState(null);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      setPreviewUrl(URL.createObjectURL(selectedFile));
    }
  };

  const handleReportChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setReportFile(selectedFile);
      setReportPreviewName(selectedFile.name);
    }
  };

  const handleInputChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please select an MRI image.");
      return;
    }

    setLoading(true);
    setError(null);

    const submitData = new FormData();
    submitData.append('file', file);
    if (reportFile) {
      submitData.append('medical_report', reportFile);
    }
    
    submitData.append('patient_name', formData.patient_name.trim());
    submitData.append('dob', formData.dob.trim());
    submitData.append('mobile', formData.mobile.trim());
    submitData.append('parent_name', formData.parent_name.trim());

    try {
      const response = await api.post('/api/analyze', submitData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setResults(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "An error occurred during analysis.");
    } finally {
      setLoading(false);
    }
  };

  const ImageCard = ({ src, alt, label, color }) => (
    <div style={{ position: 'relative', group: 'img-card' }} className="image-card">
      <div style={{ 
        border: '1px solid var(--glass-border)', 
        borderRadius: '8px', 
        overflow: 'hidden',
        position: 'relative',
        backgroundColor: 'rgba(0,0,0,0.2)',
        cursor: 'pointer'
      }} onClick={() => setZoomedImage({src, alt})}>
        <img src={src} alt={alt} style={{ width: '100%', display: 'block' }} />
        
        {/* Overlay hover effect - using inline styles normally this would be in CSS but we can simulate it */}
        <div className="zoom-overlay" style={{
          position: 'absolute', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.4)', display: 'flex', alignItems: 'center', justifyContent: 'center',
          opacity: 0, transition: 'opacity 0.2s', color: 'white'
        }}>
          <Maximize2 size={32} />
        </div>
      </div>
      <p style={{ textAlign: 'center', fontSize: '0.8rem', color: color, marginTop: '0.5rem', fontWeight: 500 }}>
        {label}
      </p>
    </div>
  );

  return (
    <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
      
      {/* ZOOM MODAL */}
      {zoomedImage && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          backgroundColor: 'rgba(0,0,0,0.9)', zIndex: 100000,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          animation: 'fadeIn 0.2s'
        }} onClick={() => setZoomedImage(null)}>
          <button style={{
            position: 'absolute', top: '2rem', right: '2rem',
            background: 'rgba(255,255,255,0.1)', border: 'none', color: 'white',
            width: '40px', height: '40px', borderRadius: '50%', cursor: 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center'
          }}>
            <X size={24} />
          </button>
          <img src={zoomedImage.src} alt={zoomedImage.alt} style={{ maxWidth: '90%', maxHeight: '90%', borderRadius: '8px', boxShadow: '0 0 30px rgba(0,0,0,0.5)' }} />
          <p style={{ position: 'absolute', bottom: '2rem', color: 'white', fontSize: '1.2rem', fontWeight: 600 }}>
            {zoomedImage.alt}
          </p>
        </div>
      )}

      <h2 style={{ fontSize: '2rem', marginBottom: '2rem', borderBottom: '1px solid var(--glass-border)', paddingBottom: '1rem' }}>
        Single Image Analysis
      </h2>

      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(300px, 1fr) 2fr', gap: '2rem' }}>
        
        {/* Left Column: Form & Upload */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          
          <div className="glass-card">
            <p className="section-label"> Clinical Scans & Reports</p>
            
            <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '1.5rem', marginBottom: '1rem' }}>
              {/* MRI Upload */}
              <div style={{ 
                border: '2px dashed var(--accent-blue)', 
                borderRadius: '12px', 
                padding: '2rem', 
                textAlign: 'center',
                background: 'rgba(255,255,255,0.02)',
                cursor: 'pointer',
                transition: 'all 0.3s'
              }} onClick={() => document.getElementById('fileUpload').click()}>
                <input type="file" id="fileUpload" hidden accept="image/*" onChange={handleFileChange} />
                
                {previewUrl ? (
                  <img src={previewUrl} alt="Preview" style={{ maxWidth: '100%', maxHeight: '120px', borderRadius: '8px' }} />
                ) : (
                  <>
                    <UploadCloud size={48} style={{ color: 'var(--accent-blue)', marginBottom: '1rem' }} />
                    <p style={{ color: 'var(--text-muted)' }}>MRI Scan (Required)<br/><small>PNG, JPG</small></p>
                  </>
                )}
              </div>

              {/* Medical Report Upload */}
              <div style={{ 
                border: '2px dashed var(--accent-purple)', 
                borderRadius: '12px', 
                padding: '1.5rem', 
                textAlign: 'center',
                background: 'rgba(255,255,255,0.02)',
                cursor: 'pointer',
                transition: 'all 0.3s'
              }} onClick={() => document.getElementById('reportUpload').click()}>
                <input type="file" id="reportUpload" hidden accept=".pdf,.png,.jpg,.jpeg" onChange={handleReportChange} />
                
                {reportPreviewName ? (
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                    <FileText size={32} style={{ color: 'var(--accent-purple)', marginBottom: '0.5rem' }} />
                    <p style={{ margin: 0, color: 'var(--text-primary)', wordBreak: 'break-all' }}>{reportPreviewName}</p>
                  </div>
                ) : (
                  <>
                    <FileText size={32} style={{ color: 'var(--accent-purple)', marginBottom: '0.5rem' }} />
                    <p style={{ color: 'var(--text-muted)' }}>Medical Report (Optional)<br/><small>PDF, PNG, JPG</small></p>
                  </>
                )}
              </div>
            </div>
          </div>

          <div className="glass-card">
            <p className="section-label"> Patient Information</p>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label>Patient Name *</label>
                <input type="text" name="patient_name" className="input-field" required onChange={handleInputChange} />
              </div>
              <div className="form-group">
                <label>Date of Birth *</label>
                <input type="date" name="dob" className="input-field" required onChange={handleInputChange} />
              </div>
              <div className="form-group">
                <label>Mobile Number *</label>
                <input type="tel" name="mobile" className="input-field" required onChange={handleInputChange} pattern="[0-9]{10}" placeholder="10 digits"/>
              </div>
              <div className="form-group">
                <label>Parent/Guardian Name *</label>
                <input type="text" name="parent_name" className="input-field" required onChange={handleInputChange} />
              </div>

              {error && <div style={{ color: 'var(--danger)', marginBottom: '1rem', padding: '0.75rem', background: 'rgba(239, 68, 68, 0.1)', borderRadius: '8px' }}>{error}</div>}

              <button type="submit" className="btn-primary" style={{ width: '100%', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '0.5rem' }} disabled={loading}>
                {loading ? <><Loader className="spinner" size={18}/> Analyzing...</> : <><Send size={18}/> Proceed with Analysis</>}
              </button>
            </form>
          </div>
        </div>

        {/* Right Column: Results */}
        <div className="glass-card" style={{ display: 'flex', flexDirection: 'column' }}>
          <p className="section-label"> Analysis Results</p>
          
          {!results && !loading && (
            <div style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
              Submit an image to see analysis results here.
            </div>
          )}

          {loading && (
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: 'var(--accent-primary)' }}>
              <Loader className="spinner" size={48} style={{ marginBottom: '1rem' }} />
              <h3>Processing with YOLOv26-seg...</h3>
            </div>
          )}

          {results && !loading && (
            <div style={{ animation: 'fadeIn 0.5s ease-out' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem', marginBottom: '2rem' }}>
                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '1.5rem', borderRadius: '12px', textAlign: 'center' }}>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', textTransform: 'uppercase', marginBottom: '0.5rem' }}>Tumors Detected</p>
                  <h3 style={{ fontSize: '2rem', margin: 0 }}>{results.metrics.num_detections}</h3>
                </div>
                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '1.5rem', borderRadius: '12px', textAlign: 'center' }}>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', textTransform: 'uppercase', marginBottom: '0.5rem' }}>Confidence</p>
                  <h3 style={{ fontSize: '2rem', margin: 0 }}>{(results.metrics.confidence * 100).toFixed(1)}%</h3>
                </div>
                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '1.5rem', borderRadius: '12px', textAlign: 'center' }}>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', textTransform: 'uppercase', marginBottom: '0.5rem' }}>Tumor Types</p>
                  <h3 style={{ fontSize: '1.2rem', margin: 0, textTransform: 'capitalize' }}>{results.metrics.tumor_types.join(', ') || 'None'}</h3>
                </div>
                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '1.5rem', borderRadius: '12px', textAlign: 'center' }}>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', textTransform: 'uppercase', marginBottom: '0.5rem' }}>Estimated Area</p>
                  <h3 style={{ fontSize: '1.2rem', margin: 0, wordBreak: 'break-word' }}>{results.metrics.area ? `${results.metrics.area.toLocaleString()} px` : 'N/A'}</h3>
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                <h4 style={{ margin: 0 }}>Visualizations (Click to expand)</h4>
                {results.pdf_url && (
                  <a href={`http://localhost:8000${results.pdf_url}`} target="_blank" rel="noreferrer" 
                    style={{ background: 'var(--accent-primary)', color: 'white', padding: '0.5rem 1rem', borderRadius: '8px', textDecoration: 'none', display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 500, fontSize: '0.9rem', transition: 'background 0.2s' }}
                    onMouseOver={(e) => e.currentTarget.style.background = 'var(--accent-primary-hover)'}
                    onMouseOut={(e) => e.currentTarget.style.background = 'var(--accent-primary)'}
                  >
                    <FileText size={16} /> Download Full Report
                  </a>
                )}
              </div>
              
              {results.images.unet ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  {/* Row 1: Original and YOLO Det */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                    <ImageCard src={`http://localhost:8000${results.images.original}`} alt="Original MRI" label="Original MRI" color="var(--text-muted)" />
                    <ImageCard src={`http://localhost:8000${results.images.detection}`} alt="YOLO Detection" label="YOLO Detection" color="#38bdf8" />
                  </div>
                  {/* Row 2: Unet stages */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
                    <ImageCard src={`http://localhost:8000${results.images.unet_mask}`} alt="UNET Mask" label="UNET Mask" color="#64748b" />
                    <ImageCard src={`http://localhost:8000${results.images.unet}`} alt="UNET Colored" label="UNET Colored" color="#ef4444" />
                    <ImageCard src={`http://localhost:8000${results.images.combined}`} alt="Combined View" label="Combined View" color="#a855f7" />
                  </div>
                </div>
              ) : (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                  <ImageCard src={`http://localhost:8000${results.images.original}`} alt="Original MRI" label="Original MRI" color="var(--text-muted)" />
                  <ImageCard src={`http://localhost:8000${results.images.detection}`} alt="YOLO Detection" label="YOLO Detection" color="#38bdf8" />
                </div>
              )}

              {/* MedGemma Summary Block */}
              {results.ai_tumor_summary && (
                <div style={{ marginTop: '2rem', padding: '1.5rem', background: 'rgba(245, 158, 11, 0.05)', border: '1px solid rgba(245, 158, 11, 0.2)', borderRadius: '12px' }}>
                  <h4 style={{ margin: '0 0 1rem 0', color: '#f59e0b', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    🤖 MedGemma AI Clinical Interpretation
                  </h4>
                  <div style={{ color: 'var(--text-muted)', fontSize: '0.95rem', lineHeight: '1.6', whiteSpace: 'pre-line' }}>
                    {results.ai_tumor_summary}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
      
      <style>{`
        .spinner { animation: spin 2s linear infinite; }
        @keyframes spin { 100% { transform: rotate(360deg); } }
        
        .image-card:hover .zoom-overlay {
          opacity: 1 !important;
        }
      `}</style>
    </div>
  );
}
