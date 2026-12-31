import React, { useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Camera, FileImage, Lock, Sparkles, Trash2, UploadCloud } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { ScanItem } from '../types';
import { DisclaimerBanner } from '../components/DisclaimerBanner';

export function UploadScanPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);

  const [files, setFiles] = useState<File[]>([]);
  const [regionHint, setRegionHint] = useState('auto');
  const [note, setNote] = useState('');
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const allowedExt = ['.jpg', '.jpeg', '.png', '.dcm', '.dicom', '.pdf'];

  const addFiles = (incoming: FileList | null) => {
    if (!incoming) return;
    setError(null);
    const accepted: File[] = [];
    for (const f of Array.from(incoming)) {
      const ext = f.name.slice(f.name.lastIndexOf('.')).toLowerCase();
      if (!allowedExt.includes(ext)) {
        setError(`Unsupported file '${f.name}'. Accepted: JPG, JPEG, PNG, DICOM (.dcm), PDF.`);
        continue;
      }
      if (f.size > 25 * 1024 * 1024) {
        setError(`File '${f.name}' exceeds the 25 MB limit.`);
        continue;
      }
      accepted.push(f);
    }
    setFiles((prev) => [...prev, ...accepted].slice(0, 60));
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      navigate('/login');
      return;
    }
    if (files.length === 0) {
      setError('Please select at least one scan image, DICOM file, or PDF report.');
      return;
    }

    setError(null);
    setUploading(true);
    setProgress(25);

    const formData = new FormData();
    files.forEach((f) => formData.append('files', f));
    formData.append('body_region_hint', regionHint);
    formData.append('patient_note', note);

    const timer = setInterval(() => {
      setProgress((p) => (p < 85 ? p + 12 : p));
    }, 250);

    try {
      const scan = await apiFetch<ScanItem>('/api/scans/upload', {
        method: 'POST',
        body: formData,
      });
      setProgress(100);
      clearInterval(timer);
      navigate(`/results/${scan.id}`);
    } catch (err) {
      clearInterval(timer);
      setProgress(0);
      setError(err instanceof Error ? err.message : 'Upload failed.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-widest text-tealcare-600">Encrypted Upload</span>
          <h1 className="mt-1 text-3xl font-extrabold text-slate-900">Upload Medical Image or CT Series</h1>
          <p className="mt-1 text-sm text-slate-600">
            Supports JPG, JPEG, PNG, DICOM (.dcm), PDF reports, and multi-slice CT uploads (up to 60 slices).
          </p>
        </div>
        <Link to="/results/demo-synthetic-cxr-001" className="btn-secondary text-xs">
          <Sparkles className="h-4 w-4 text-tealcare-600" /> View Synthetic Demo Report
        </Link>
      </div>

      <DisclaimerBanner compact />

      {!user && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brand-200 bg-brand-50 px-4 py-3 text-sm text-brand-900">
          <span>Please log in to securely upload and encrypt medical scans under your private account.</span>
          <Link to="/login" className="btn-primary py-1.5 text-xs">Log In</Link>
        </div>
      )}

      <form onSubmit={handleUpload} className="card mt-6 p-6 sm:p-8">
        {/* Dropzone */}
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            addFiles(e.dataTransfer.files);
          }}
          className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-10 text-center transition ${
            dragging ? 'border-tealcare-500 bg-tealcare-50/50' : 'border-slate-300 bg-slate-50/70 hover:border-brand-400'
          }`}
        >
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-100 text-brand-600">
            <UploadCloud className="h-7 w-7" />
          </div>
          <h3 className="mt-4 text-base font-bold text-slate-900">Drag & drop your X-ray, CT series, or PDF here</h3>
          <p className="mt-1 text-xs text-slate-500">
            Max 25 MB per file • Upload multiple DICOM/PNG slices together for CT series grouping
          </p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <button type="button" onClick={() => fileInputRef.current?.click()} className="btn-primary">
              Browse Files
            </button>
            <button type="button" onClick={() => cameraInputRef.current?.click()} className="btn-secondary">
              <Camera className="h-4 w-4" /> Mobile Camera
            </button>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".jpg,.jpeg,.png,.dcm,.dicom,.pdf"
            className="hidden"
            onChange={(e) => addFiles(e.target.files)}
          />
          <input
            ref={cameraInputRef}
            type="file"
            accept="image/*"
            capture="environment"
            className="hidden"
            onChange={(e) => addFiles(e.target.files)}
          />
        </div>

        {/* Selected Files Preview */}
        {files.length > 0 && (
          <div className="mt-6">
            <div className="mb-2 flex items-center justify-between">
              <span className="label mb-0">Selected Files ({files.length})</span>
              <button type="button" onClick={() => setFiles([])} className="text-xs font-semibold text-rose-600 hover:underline">
                Clear All
              </button>
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {files.slice(0, 12).map((f, idx) => (
                <div key={`${f.name}-${idx}`} className="flex items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs">
                  <div className="flex min-w-0 items-center gap-2">
                    <FileImage className="h-4 w-4 shrink-0 text-brand-600" />
                    <span className="truncate font-medium text-slate-800">{f.name}</span>
                    <span className="shrink-0 text-slate-400">{(f.size / 1024).toFixed(0)} KB</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                    className="text-slate-400 hover:text-rose-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
            {files.length > 12 && (
              <p className="mt-2 text-xs text-slate-500">+{files.length - 12} more slice(s) included in this series.</p>
            )}
          </div>
        )}

        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label">Anatomical Region Hint (Optional)</label>
            <select className="input" value={regionHint} onChange={(e) => setRegionHint(e.target.value)}>
              <option value="auto">Auto-detect from DICOM / metadata</option>
              <option value="Chest / Thorax">Chest / Thorax</option>
              <option value="Brain / Head">Brain / Head</option>
              <option value="Musculoskeletal / Bone">Musculoskeletal / Bone</option>
              <option value="Spine">Spine</option>
              <option value="Abdomen / Pelvis">Abdomen / Pelvis</option>
            </select>
          </div>
          <div>
            <label className="label">Brief Context / Symptoms (Optional)</label>
            <input
              className="input"
              placeholder="e.g., Persistent cough for 2 weeks"
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
          </div>
        </div>

        {error && <div className="mt-4 rounded-xl bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>}

        {uploading && (
          <div className="mt-5">
            <div className="mb-1 flex justify-between text-xs font-semibold text-brand-700">
              <span>Encrypting (AES-256-GCM) & running quality/modality checks...</span>
              <span>{progress}%</span>
            </div>
            <div className="h-2.5 overflow-hidden rounded-full bg-slate-200">
              <div className="h-full rounded-full bg-gradient-to-r from-brand-600 to-tealcare-500 transition-all" style={{ width: `${progress}%` }} />
            </div>
          </div>
        )}

        <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border-t border-slate-100 pt-5">
          <div className="inline-flex items-center gap-1.5 text-xs text-slate-500">
            <Lock className="h-4 w-4 text-tealcare-600" />
            Sensitive DICOM patient tags are stripped automatically.
          </div>
          <button type="submit" disabled={uploading || files.length === 0} className="btn-primary px-6 py-3">
            <UploadCloud className="h-4 w-4" /> {uploading ? 'Processing...' : 'Upload & Inspect Scan'}
          </button>
        </div>
      </form>
    </div>
  );
}
