import { useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { Check, Copy, Download, Link2, Lock, ShieldCheck, Trash2 } from 'lucide-react';
import { apiFetch, apiUrl, withTokenQuery } from '../lib/api';
import type { ScanItem } from '../types';
import { useAuth } from '../context/AuthContext';
import { DisclaimerBanner } from '../components/DisclaimerBanner';

interface SharedPayload {
  scan_id: string;
  detected_modality: string;
  anatomical_region: string;
  slice_count: number;
  is_synthetic_example: boolean;
  expires_at: string;
  simple_summary?: string | null;
  professional_summary?: string | null;
  model_status: string;
  doctor_review_status: string;
  doctor_final_assessment?: string | null;
}

export function MedicalReportPage() {
  const { scanId } = useParams();
  const [params] = useSearchParams();
  const shareToken = params.get('share');
  const { user } = useAuth();

  const [scan, setScan] = useState<ScanItem | null>(null);
  const [shared, setShared] = useState<SharedPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [consent, setConsent] = useState(false);
  const [hours, setHours] = useState(72);
  const [generatedUrl, setGeneratedUrl] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [links, setLinks] = useState<{ id: string; expires_at: string; revoked: boolean; access_count: number }[]>([]);

  useEffect(() => {
    setError(null);
    if (shareToken) {
      apiFetch<SharedPayload>(`/api/sharing/access/${shareToken}`)
        .then(setShared)
        .catch((e) => setError(e instanceof Error ? e.message : 'Invalid or expired share link.'));
      return;
    }
    const endpoint = scanId === 'demo-synthetic-cxr-001' ? '/api/scans/demo/synthetic' : `/api/scans/${scanId}`;
    apiFetch<ScanItem>(endpoint)
      .then(setScan)
      .catch((e) => setError(e instanceof Error ? e.message : 'Unable to load medical report.'));

    if (user) {
      apiFetch<typeof links>('/api/sharing/links').then(setLinks).catch(() => {});
    }
  }, [scanId, shareToken, user]);

  const createShareLink = async () => {
    if (!scan || !consent) return;
    setError(null);
    try {
      const res = await apiFetch<{ share_url: string; id: string }>('/api/sharing/links', {
        method: 'POST',
        body: JSON.stringify({
          scan_id: scan.id,
          include_original_image: true,
          include_ai_summary: true,
          expires_in_hours: hours,
          explicit_consent: true,
        }),
      });
      setGeneratedUrl(res.share_url);
      apiFetch<typeof links>('/api/sharing/links').then(setLinks).catch(() => {});
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not create share link.');
    }
  };

  const revokeLink = async (id: string) => {
    await apiFetch(`/api/sharing/links/${id}`, { method: 'DELETE' });
    setLinks((prev) => prev.map((l) => (l.id === id ? { ...l, revoked: true } : l)));
  };

  if (shareToken) {
    if (error) {
      return (
        <div className="mx-auto max-w-xl px-4 py-16 text-center">
          <Lock className="mx-auto h-10 w-10 text-rose-500" />
          <h1 className="mt-3 text-xl font-bold text-slate-900">Share Link Unavailable</h1>
          <p className="mt-2 text-sm text-slate-600">{error}</p>
        </div>
      );
    }
    if (!shared) return <div className="py-16 text-center text-slate-500">Verifying secure share token...</div>;
    return (
      <div className="mx-auto max-w-4xl px-4 py-10">
        <div className="card p-8">
          <div className="flex items-center justify-between border-b border-slate-100 pb-4">
            <div>
              <span className="badge bg-tealcare-50 text-tealcare-800 border border-tealcare-200">
                <ShieldCheck className="h-3.5 w-3.5" /> Time-Limited Shared Report (De-identified)
              </span>
              <h1 className="mt-2 text-2xl font-extrabold text-slate-900">{shared.detected_modality} — {shared.anatomical_region}</h1>
            </div>
            <div className="text-right text-xs text-slate-500">
              Expires: {new Date(shared.expires_at).toLocaleString()}
            </div>
          </div>
          <div className="mt-4"><DisclaimerBanner compact /></div>
          {shared.simple_summary && (
            <div className="mt-5">
              <h3 className="label">Preliminary Summary</h3>
              <p className="whitespace-pre-line text-sm text-slate-700">{shared.simple_summary}</p>
            </div>
          )}
          {shared.doctor_final_assessment && (
            <div className="mt-5 rounded-xl border border-tealcare-200 bg-tealcare-50 p-4 text-sm text-tealcare-950">
              <strong>Independent Doctor Assessment:</strong> {shared.doctor_final_assessment}
            </div>
          )}
        </div>
      </div>
    );
  }

  if (error || !scan || !scan.report) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16 text-center">
        <p className="text-sm text-rose-600">{error || 'Loading report...'}</p>
      </div>
    );
  }

  const r = scan.report;
  const pdfUrl = scan.is_synthetic_example ? apiUrl(scan.pdf_report_url) : withTokenQuery(scan.pdf_report_url);

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900">Medical Report Details</h1>
          <p className="text-xs text-slate-500">Report ID: {r.id} • Scan ID: {scan.id}</p>
        </div>
        <div className="flex gap-2.5">
          <Link to={`/results/${scan.id}`} className="btn-secondary">Back to Results</Link>
          <a href={pdfUrl} target="_blank" rel="noreferrer" className="btn-primary">
            <Download className="h-4 w-4" /> Download PDF Report
          </a>
        </div>
      </div>

      <div className="mt-4"><DisclaimerBanner compact /></div>

      <div className="card mt-6 space-y-6 p-6 sm:p-8">
        <div className="grid gap-4 border-b border-slate-100 pb-5 sm:grid-cols-3 text-sm">
          <div><span className="label">Patient Reference</span><strong>{scan.patient_name}</strong></div>
          <div><span className="label">Modality / Region</span><strong>{scan.detected_modality} • {scan.anatomical_region}</strong></div>
          <div><span className="label">Model Status</span><strong className="capitalize">{r.model_status.replace('_', ' ')}</strong></div>
        </div>

        <div>
          <h2 className="text-base font-bold text-slate-900">Simple Patient Summary</h2>
          <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-700">{r.simple_summary}</p>
        </div>

        <div>
          <h2 className="text-base font-bold text-slate-900">Professional Structured Summary</h2>
          <pre className="mt-2 whitespace-pre-wrap rounded-xl bg-slate-50 p-4 font-mono text-xs text-slate-800">{r.professional_summary}</pre>
        </div>

        <div>
          <h2 className="text-base font-bold text-slate-900">Limitations & Safety Notes</h2>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
            {r.limitations.map((l, i) => <li key={i}>{l}</li>)}
          </ul>
        </div>
      </div>

      {/* Secure Share Link Generator */}
      {user && (
        <div className="card mt-6 p-6">
          <div className="flex items-center gap-2">
            <Link2 className="h-5 w-5 text-tealcare-600" />
            <h2 className="text-lg font-bold text-slate-900">Create Time-Limited Secure Share Link</h2>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Sharing is always opt-in, time-limited, and revocable. Sensitive identifiers are masked on shared links.
          </p>

          <div className="mt-4 flex flex-wrap items-end gap-4">
            <div>
              <label className="label">Link Expiry</label>
              <select className="input" value={hours} onChange={(e) => setHours(Number(e.target.value))}>
                <option value={24}>24 Hours</option>
                <option value={72}>72 Hours</option>
                <option value={168}>7 Days</option>
              </select>
            </div>
            <label className="flex cursor-pointer items-center gap-2 pb-2 text-xs font-medium text-slate-700">
              <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="h-4 w-4 rounded" />
              I explicitly consent to generating a shareable link for this report.
            </label>
            <button onClick={createShareLink} disabled={!consent} className="btn-teal">
              Generate Secure Link
            </button>
          </div>

          {generatedUrl && (
            <div className="mt-4 flex items-center gap-2 rounded-xl border border-tealcare-200 bg-tealcare-50 p-3 text-xs">
              <input readOnly value={generatedUrl} className="flex-1 bg-transparent font-mono text-tealcare-900 outline-none" />
              <button
                onClick={async () => {
                  await navigator.clipboard.writeText(generatedUrl);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 2000);
                }}
                className="btn-secondary py-1.5 text-xs"
              >
                {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? 'Copied' : 'Copy'}
              </button>
            </div>
          )}

          {links.length > 0 && (
            <div className="mt-5 border-t border-slate-100 pt-4">
              <h3 className="label">Your Recent Share Links</h3>
              <div className="space-y-2">
                {links.slice(0, 5).map((l) => (
                  <div key={l.id} className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2 text-xs">
                    <span>
                      Expires {new Date(l.expires_at).toLocaleDateString()} • Views: {l.access_count} •{' '}
                      <strong className={l.revoked ? 'text-rose-600' : 'text-tealcare-700'}>
                        {l.revoked ? 'Revoked' : 'Active'}
                      </strong>
                    </span>
                    {!l.revoked && (
                      <button onClick={() => revokeLink(l.id)} className="inline-flex items-center gap-1 font-semibold text-rose-600 hover:underline">
                        <Trash2 className="h-3.5 w-3.5" /> Revoke
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
