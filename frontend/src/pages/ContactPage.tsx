import React, { useState } from 'react';
import { CheckCircle2, Mail, MapPin, Phone, Send } from 'lucide-react';
import { apiFetch } from '../lib/api';

export function ContactPage() {
  const [form, setForm] = useState({ name: '', email: '', phone: '', subject: '', message: '' });
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await apiFetch('/api/system/contact', { method: 'POST', body: JSON.stringify(form) });
      setSubmitted(true);
      setForm({ name: '', email: '', phone: '', subject: '', message: '' });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to send message.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6">
      <div className="grid gap-8 lg:grid-cols-5">
        <div className="lg:col-span-2">
          <span className="text-xs font-bold uppercase tracking-widest text-tealcare-600">Support</span>
          <h1 className="mt-2 text-3xl font-extrabold text-slate-900">Contact Us</h1>
          <p className="mt-3 text-sm text-slate-600">
            Questions about onboarding your hospital, doctor verification, privacy requests, or technical integrations? Reach out to our team.
          </p>
          <div className="mt-6 space-y-4 text-sm text-slate-700">
            <div className="flex items-center gap-3"><Mail className="h-5 w-5 text-brand-600" /> support@mediscan.demo</div>
            <div className="flex items-center gap-3"><Phone className="h-5 w-5 text-brand-600" /> +91 80 4000 0000 (Demo)</div>
            <div className="flex items-center gap-3"><MapPin className="h-5 w-5 text-brand-600" /> Bengaluru, Karnataka, India</div>
          </div>
          <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
            <strong>For Medical Emergencies:</strong> Do not use this contact form. Please visit the nearest hospital emergency department or call <strong>108 / 112</strong> immediately.
          </div>
        </div>

        <div className="card p-6 lg:col-span-3">
          {submitted ? (
            <div className="py-10 text-center">
              <CheckCircle2 className="mx-auto h-12 w-12 text-tealcare-600" />
              <h3 className="mt-3 text-xl font-bold text-slate-900">Message Received</h3>
              <p className="mt-1 text-sm text-slate-600">Thank you for reaching out. Our support team will respond shortly.</p>
              <button onClick={() => setSubmitted(false)} className="btn-secondary mt-5">Send Another Message</button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              {error && <div className="rounded-xl bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>}
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Full Name</label>
                  <input required className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
                </div>
                <div>
                  <label className="label">Email</label>
                  <input required type="email" className="input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
                </div>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Phone (Optional)</label>
                  <input className="input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                </div>
                <div>
                  <label className="label">Subject</label>
                  <input required className="input" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} />
                </div>
              </div>
              <div>
                <label className="label">Message</label>
                <textarea required rows={4} className="input" value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} />
              </div>
              <button type="submit" disabled={loading} className="btn-primary w-full">
                <Send className="h-4 w-4" /> {loading ? 'Sending...' : 'Send Message'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
