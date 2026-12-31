import { useEffect, useState } from 'react';
import { Check, Copy, ExternalLink, Info, MessageCircle, Send, Shield, X } from 'lucide-react';
import { apiFetch } from '../lib/api';
import type { Doctor } from '../types';

interface Props {
  doctor: Doctor;
  scanId?: string;
  onClose: () => void;
}

interface PreparedResponse {
  integration_status: string;
  doctor_name: string;
  doctor_whatsapp: string | null;
  message_preview: string;
  safe_wame_url: string | null;
  secure_report_url: string | null;
  privacy_notice: string;
  send_result?: { status: string; message?: string };
}

export function WhatsAppModal({ doctor, scanId, onClose }: Props) {
  const [preferredDate, setPreferredDate] = useState(
    new Date(Date.now() + 86400000).toISOString().slice(0, 10)
  );
  const [preferredTime, setPreferredTime] = useState('11:00');
  const [includeShareLink, setIncludeShareLink] = useState(Boolean(scanId));
  const [explicitConsent, setExplicitConsent] = useState(false);
  const [prepared, setPrepared] = useState<PreparedResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPreview = async (withLink: boolean, consent: boolean) => {
    setError(null);
    setLoading(true);
    try {
      const res = await apiFetch<PreparedResponse>('/api/sharing/whatsapp/prepare', {
        method: 'POST',
        body: JSON.stringify({
          doctor_id: doctor.id,
          scan_id: scanId || null,
          preferred_date: preferredDate,
          preferred_time: preferredTime,
          include_share_link: withLink,
          explicit_consent: consent,
        }),
      });
      setPrepared(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Please log in to prepare a WhatsApp consultation request.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPreview(false, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSendCloud = async () => {
    if (!explicitConsent) {
      setError('Please tick the consent checkbox before sending.');
      return;
    }
    setLoading(true);
    setError(null);
    setStatusMsg(null);
    try {
      const res = await apiFetch<PreparedResponse>('/api/sharing/whatsapp/send', {
        method: 'POST',
        body: JSON.stringify({
          doctor_id: doctor.id,
          scan_id: scanId || null,
          preferred_date: preferredDate,
          preferred_time: preferredTime,
          include_share_link: includeShareLink,
          explicit_consent: true,
        }),
      });
      setPrepared(res);
      if (res.send_result?.status === 'sent') {
        setStatusMsg('Consultation request sent via official WhatsApp Business Cloud API.');
      } else {
        setStatusMsg(
          res.send_result?.message ||
            'WhatsApp Business Cloud API is not configured on this server. Copy the message below or open the privacy-safe WhatsApp launcher.'
        );
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to send request.');
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = async () => {
    if (!prepared) return;
    await navigator.clipboard.writeText(prepared.message_preview);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm">
      <div className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
              <MessageCircle className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-slate-900">WhatsApp Consultation Request</h3>
              <p className="text-xs text-slate-500">To {doctor.full_name} • {doctor.hospital_name}</p>
            </div>
          </div>
          <button onClick={onClose} className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600">
            <X className="h-5 w-5" />
          </button>
        </div>

        {prepared && prepared.integration_status === 'not_configured' && (
          <div className="mt-4 flex items-start gap-2 rounded-xl border border-blue-200 bg-blue-50 p-3 text-xs text-blue-900">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-600" />
            <span>
              <strong>WhatsApp Business Cloud API Status:</strong> Not configured on this server. You can preview, copy, or launch a privacy-safe WhatsApp draft manually. No messages are sent automatically.
            </span>
          </div>
        )}

        <div className="mt-4 grid grid-cols-2 gap-3">
          <div>
            <label className="label">Preferred Date</label>
            <input type="date" className="input" value={preferredDate} onChange={(e) => setPreferredDate(e.target.value)} />
          </div>
          <div>
            <label className="label">Preferred Time</label>
            <input type="time" className="input" value={preferredTime} onChange={(e) => setPreferredTime(e.target.value)} />
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-4">
          {scanId && (
            <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
              <input
                type="checkbox"
                checked={includeShareLink}
                onChange={(e) => setIncludeShareLink(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-tealcare-600 focus:ring-tealcare-500"
              />
              Include time-limited secure report link (72 hrs)
            </label>
          )}
          <button
            type="button"
            onClick={() => loadPreview(includeShareLink && explicitConsent, explicitConsent)}
            className="text-xs font-semibold text-brand-600 hover:underline"
          >
            Refresh Preview
          </button>
        </div>

        {error && <div className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">{error}</div>}
        {statusMsg && <div className="mt-3 rounded-xl bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-800">{statusMsg}</div>}

        <div className="mt-4">
          <div className="mb-1.5 flex items-center justify-between">
            <span className="label mb-0">Message Preview</span>
            <button onClick={handleCopy} className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline">
              {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? 'Copied' : 'Copy Message'}
            </button>
          </div>
          <pre className="whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs leading-relaxed text-slate-700">
            {loading && !prepared ? 'Preparing message...' : prepared?.message_preview || 'Log in to generate your personalized request.'}
          </pre>
        </div>

        <label className="mt-4 flex cursor-pointer items-start gap-2.5 rounded-xl border border-tealcare-200 bg-tealcare-50/60 p-3 text-xs text-slate-800">
          <input
            type="checkbox"
            checked={explicitConsent}
            onChange={(e) => setExplicitConsent(e.target.checked)}
            className="mt-0.5 h-4 w-4 rounded border-slate-300 text-tealcare-600"
          />
          <span>
            <strong className="inline-flex items-center gap-1 text-tealcare-900">
              <Shield className="h-3.5 w-3.5" /> Explicit Consent Required:
            </strong>{' '}
            I explicitly consent to sharing the selected consultation details{scanId ? ' and time-limited report link' : ''} with {doctor.full_name}.
          </span>
        </label>

        <div className="mt-5 flex flex-wrap justify-end gap-2.5">
          <button onClick={onClose} className="btn-secondary">Cancel</button>
          {prepared?.safe_wame_url && (
            <a
              href={prepared.safe_wame_url}
              target="_blank"
              rel="noreferrer"
              className="btn-secondary border-emerald-300 text-emerald-800 hover:bg-emerald-50"
            >
              <ExternalLink className="h-4 w-4" /> Open Safe WhatsApp Draft
            </a>
          )}
          <button
            onClick={handleSendCloud}
            disabled={loading || !explicitConsent}
            className="btn-teal bg-emerald-600 hover:bg-emerald-700"
          >
            <Send className="h-4 w-4" /> Send via Cloud API
          </button>
        </div>
      </div>
    </div>
  );
}
