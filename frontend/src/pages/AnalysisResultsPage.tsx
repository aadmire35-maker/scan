import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  CalendarCheck,
  CheckCircle2,
  Download,
  FileText,
  FlaskConical,
  Info,
  ShieldCheck,
  Stethoscope,
} from 'lucide-react';
import { apiFetch, apiUrl, withTokenQuery } from '../lib/api';
import type { ScanItem } from '../types';
import { ModelStatusBadge } from '../components/StatusBadge';
import { DisclaimerBanner } from '../components/DisclaimerBanner';

export function AnalysisResultsPage() {
  const { scanId } = useParams();
  const [scan, setScan] = useState<ScanItem | null>(null);
  const [tab, setTab] = useState<'simple' | 'professional'>('simple');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const endpoint =
      !scanId || scanId === 'demo-synthetic-cxr-001'
        ? '/api/scans/demo/synthetic'
        : `/api/scans/${scanId}`;
    apiFetch<ScanItem>(endpoint)
      .then(setScan)
      .catch((e) => setError(e instanceof Error ? e.message : 'Unable to load scan report.'))
      .finally(() => setLoading(false));
  }, [scanId]);

  if (loading) return <div className="mx-auto max-w-6xl px-4 py-16 text-center text-slate-500">Loading analysis results...</div>;
  if (error || !scan || !scan.report) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <h2 className="text-xl font-bold text-slate-900">Scan Report Unavailable</h2>
        <p className="mt-2 text-sm text-slate-600">{error || 'Record not found.'}</p>
        <Link to="/upload" className="btn-primary mt-5">Upload a Scan</Link>
      </div>
    );
  }

  const r = scan.report;
  const imgUrl = scan.is_synthetic_example ? apiUrl(scan.image_preview_url) : withTokenQuery(scan.image_preview_url);
  const pdfUrl = scan.is_synthetic_example ? apiUrl(scan.pdf_report_url) : withTokenQuery(scan.pdf_report_url);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      {scan.is_synthetic_example && (
        <div className="mb-4 flex items-center gap-2.5 rounded-2xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-950">
          <FlaskConical className="h-5 w-5 shrink-0 text-amber-600" />
          <span>
            <strong>SYNTHETIC EDUCATIONAL EXAMPLE:</strong> This illustrative record demonstrates the MediScan AI workflow and report viewer. It is NOT a real patient scan or live diagnosis.
          </span>
        </div>
      )}

      {r.urgency_level === 'urgent' && (
        <div className="mb-4 flex items-start gap-3 rounded-2xl border-2 border-rose-500 bg-rose-50 p-4 text-sm text-rose-950">
          <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0 text-rose-600" />
          <div>
            <strong className="text-base">Potentially Urgent Finding Flagged</strong>
            <p className="mt-1">Please seek immediate emergency medical evaluation (dial 108 / 112 in India) rather than waiting for a routine appointment.</p>
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <ModelStatusBadge status={r.model_status} />
            <span className="badge bg-brand-50 text-brand-800 border border-brand-200">{scan.detected_modality}</span>
            <span className="badge bg-slate-100 text-slate-700 border border-slate-200">{scan.slice_count} file(s)</span>
          </div>
          <h1 className="mt-2 text-2xl font-extrabold text-slate-900 sm:text-3xl">Preliminary Imaging Report</h1>
          <p className="mt-1 text-xs text-slate-500">
            File: {scan.original_filename} • Region: {scan.anatomical_region} • Modality Source: {scan.modality_source}
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <a href={pdfUrl} target="_blank" rel="noreferrer" className="btn-secondary">
            <Download className="h-4 w-4" /> Download PDF
          </a>
          <Link to={`/reports/${scan.id}`} className="btn-secondary">
            <FileText className="h-4 w-4" /> Full Report & Share
          </Link>
          <Link to={`/book?scan=${scan.id}`} className="btn-primary">
            <CalendarCheck className="h-4 w-4" /> Book Consultation
          </Link>
        </div>
      </div>

      <div className="mt-4">
        <DisclaimerBanner compact />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-12">
        {/* Left: Original Image + Technical Metrics */}
        <div className="space-y-6 lg:col-span-5">
          <div className="card overflow-hidden">
            <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-600">Original Uploaded Image</span>
              <span className="text-[11px] text-slate-400">Encrypted at Rest</span>
            </div>
            <div className="flex min-h-[280px] items-center justify-center bg-slate-950 p-3">
              {scan.file_ext === '.pdf' ? (
                <div className="text-center text-slate-300">
                  <FileText className="mx-auto h-12 w-12 text-slate-400" />
                  <p className="mt-2 text-xs">PDF Document ({scan.original_filename})</p>
                </div>
              ) : (
                <img
                  src={imgUrl}
                  alt="Uploaded medical scan preview"
                  className="max-h-[420px] w-auto rounded-lg object-contain"
                />
              )}
            </div>
          </div>

          {/* Technical Quality Card */}
          <div className="card p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900">Technical Image Quality</h3>
              <span className="badge bg-slate-100 text-slate-700 capitalize">{r.quality.status.replace('_', ' ')}</span>
            </div>
            <p className="mt-1 text-xs text-slate-500">{r.quality.assessment_type}</p>
            <div className="mt-4 grid grid-cols-2 gap-2.5 text-xs">
              {Object.entries(r.quality.metrics || {}).map(([k, v]) => (
                v !== null && (
                  <div key={k} className="rounded-xl bg-slate-50 px-3 py-2">
                    <div className="text-[10px] font-semibold uppercase text-slate-500">{k.replace(/_/g, ' ')}</div>
                    <div className="mt-0.5 font-bold text-slate-900">{String(v)}</div>
                  </div>
                )
              ))}
            </div>
            {r.quality.issues.length > 0 && (
              <ul className="mt-3 space-y-1.5 text-xs text-amber-800">
                {r.quality.issues.map((issue, i) => (
                  <li key={i} className="flex gap-1.5">
                    <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                    <span>{issue}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* Right: Summaries, Findings, Doctor Review & Recommendations */}
        <div className="space-y-6 lg:col-span-7">
          {r.model_status === 'not_configured' && (
            <div className="card border-brand-200 bg-brand-50/60 p-5 text-sm text-brand-950">
              <div className="flex items-start gap-3">
                <Info className="mt-0.5 h-5 w-5 shrink-0 text-brand-600" />
                <div>
                  <h3 className="font-bold">AI Diagnostic Model Not Configured (Honest Safe Mode)</h3>
                  <p className="mt-1 text-xs leading-relaxed text-brand-900">
                    No clinically validated {scan.detected_modality} AI model weights are loaded on this server. MediScan AI intentionally refuses to fabricate medical abnormalities or fake confidence percentages. Your scan passed validation, technical quality inspection, and encrypted storage so a qualified doctor can review it directly.
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Tabbed Summary */}
          <div className="card overflow-hidden">
            <div className="flex border-b border-slate-200 bg-slate-50">
              <button
                onClick={() => setTab('simple')}
                className={`flex-1 py-3 text-sm font-bold transition ${
                  tab === 'simple' ? 'border-b-2 border-brand-600 bg-white text-brand-700' : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                Simple Patient Summary
              </button>
              <button
                onClick={() => setTab('professional')}
                className={`flex-1 py-3 text-sm font-bold transition ${
                  tab === 'professional' ? 'border-b-2 border-tealcare-600 bg-white text-tealcare-700' : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                Professional Medical Summary
              </button>
            </div>
            <div className="p-6">
              {tab === 'simple' ? (
                <div className="whitespace-pre-line text-sm leading-relaxed text-slate-700">{r.simple_summary}</div>
              ) : (
                <pre className="whitespace-pre-wrap rounded-xl bg-slate-50 p-4 font-mono text-xs leading-relaxed text-slate-800">
                  {r.professional_summary}
                </pre>
              )}

              {/* Findings List */}
              <div className="mt-6 border-t border-slate-100 pt-5">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">Automated Preliminary Signals</h4>
                {r.findings.length === 0 ? (
                  <p className="mt-2 text-sm text-slate-500">
                    No automated findings were generated. Always obtain an independent clinician review.
                  </p>
                ) : (
                  <div className="mt-2 space-y-2">
                    {r.findings.map((f, idx) => (
                      <div key={idx} className="flex items-center justify-between rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm">
                        <div>
                          <div className="font-semibold text-slate-900">{f.label}</div>
                          <div className="text-xs text-slate-500">{f.note || f.region}</div>
                        </div>
                        {f.confidence !== undefined && (
                          <span className="badge bg-slate-100 text-slate-700">Raw: {f.confidence}</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Next Steps */}
              <div className="mt-6 border-t border-slate-100 pt-5">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">Recommended Next Steps</h4>
                <ul className="mt-2 space-y-1.5 text-sm text-slate-700">
                  {r.recommended_next_steps.map((step, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-tealcare-600" />
                      <span>{step}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* Independent Doctor Assessment */}
          <div className={`card p-6 ${r.doctor_review_status === 'reviewed' ? 'border-tealcare-300 bg-tealcare-50/40' : ''}`}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-tealcare-600" />
                <h3 className="text-base font-bold text-slate-900">Independent Doctor Assessment</h3>
              </div>
              <span className={`badge ${r.doctor_review_status === 'reviewed' ? 'bg-tealcare-100 text-tealcare-800' : 'bg-amber-100 text-amber-800'}`}>
                {r.doctor_review_status === 'reviewed' ? 'Reviewed' : 'Pending Review'}
              </span>
            </div>
            {r.doctor_review_status === 'reviewed' ? (
              <div className="mt-3 space-y-2 text-sm text-slate-800">
                <p><strong>Reviewed by:</strong> {r.reviewed_by?.name} ({r.reviewed_by?.specialization})</p>
                <p><strong>Observations:</strong> {r.doctor_observations}</p>
                <p><strong>Final Assessment:</strong> {r.doctor_final_assessment}</p>
              </div>
            ) : (
              <p className="mt-2 text-sm text-slate-600">
                This report has not yet been reviewed by a doctor. Share your scan or book a consultation to receive a verified clinician&apos;s assessment.
              </p>
            )}
          </div>

          {/* Suggested Specialties */}
          <div className="card p-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Stethoscope className="h-5 w-5 text-brand-600" />
                <h3 className="text-base font-bold text-slate-900">Suggested Medical Specialties</h3>
              </div>
              <Link to="/doctors" className="text-xs font-semibold text-brand-600 hover:underline">
                View All Doctors
              </Link>
            </div>
            <p className="mt-1 text-xs text-slate-500">Suggestions are based on scan type/region — not an automated diagnosis.</p>
            <div className="mt-4 grid gap-3 sm:grid-cols-2">
              {r.recommended_specialties.map((sp) => (
                <Link
                  key={sp.specialty}
                  to={`/doctors?specialization=${encodeURIComponent(sp.specialty)}`}
                  className="flex items-center justify-between rounded-xl border border-slate-200 p-3.5 transition hover:border-brand-400 hover:bg-brand-50/40"
                >
                  <div>
                    <div className="text-sm font-bold text-slate-900">{sp.specialty}</div>
                    <div className="text-xs text-slate-500">{sp.reason}</div>
                  </div>
                  <ArrowRight className="h-4 w-4 shrink-0 text-brand-600" />
                </Link>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
