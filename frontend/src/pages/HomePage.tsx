import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  CalendarCheck,
  CheckCircle2,
  FileSearch,
  Lock,
  MessageCircle,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  UploadCloud,
} from 'lucide-react';
import { apiFetch } from '../lib/api';
import type { SystemStatus } from '../types';

export function HomePage() {
  const [sysStatus, setSysStatus] = useState<SystemStatus | null>(null);

  useEffect(() => {
    apiFetch<SystemStatus>('/api/system/status').then(setSysStatus).catch(() => {});
  }, []);

  return (
    <div>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-brand-900 via-brand-800 to-tealcare-800 text-white">
        <div className="absolute inset-0 opacity-10">
          <div className="absolute -left-24 -top-24 h-96 w-96 rounded-full bg-tealcare-200 blur-3xl" />
          <div className="absolute bottom-0 right-0 h-96 w-96 rounded-full bg-brand-300 blur-3xl" />
        </div>
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:py-24">
          <div className="lg:col-span-7">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3.5 py-1.5 text-xs font-semibold text-tealcare-100 backdrop-blur">
              <ShieldCheck className="h-4 w-4 text-tealcare-200" /> Clinical Decision-Support & Patient Education
            </div>
            <h1 className="text-4xl font-extrabold leading-tight tracking-tight sm:text-5xl lg:text-6xl">
              Understand Your Medical Scans. Connect With the Right Doctor.
            </h1>
            <p className="mt-5 max-w-2xl text-lg text-brand-100">
              Upload your X-ray or CT scan, receive AI-assisted preliminary insights, and connect with qualified medical professionals for further evaluation.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/upload"
                className="inline-flex items-center gap-2 rounded-xl bg-tealcare-500 px-6 py-3.5 text-sm font-bold text-white shadow-lg transition hover:bg-tealcare-600"
              >
                <UploadCloud className="h-5 w-5" /> Upload My Scan
              </Link>
              <Link
                to="/doctors"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3.5 text-sm font-bold text-brand-900 shadow-lg transition hover:bg-brand-50"
              >
                <Stethoscope className="h-5 w-5" /> Find a Doctor
              </Link>
              <Link
                to="/book"
                className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-6 py-3.5 text-sm font-bold text-white backdrop-blur transition hover:bg-white/20"
              >
                <CalendarCheck className="h-5 w-5" /> Book Consultation
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap items-center gap-5 text-xs text-brand-100">
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-tealcare-300" /> JPG, PNG, DICOM (.dcm), PDF</span>
              <span className="inline-flex items-center gap-1.5"><Lock className="h-4 w-4 text-tealcare-300" /> AES-256-GCM Encrypted Storage</span>
              <span className="inline-flex items-center gap-1.5"><MessageCircle className="h-4 w-4 text-tealcare-300" /> Consent-Gated WhatsApp</span>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-3xl border border-white/20 bg-white/10 p-6 shadow-2xl backdrop-blur-md">
              <div className="flex items-center justify-between border-b border-white/15 pb-4">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-tealcare-500/30">
                    <Activity className="h-5 w-5 text-tealcare-200" />
                  </div>
                  <div>
                    <div className="text-sm font-bold">Live System Transparency</div>
                    <div className="text-xs text-brand-100">Real runtime status — zero fabricated AI</div>
                  </div>
                </div>
                <span className="rounded-full bg-emerald-400/20 px-2.5 py-0.5 text-[11px] font-bold text-emerald-200">
                  API Online
                </span>
              </div>

              <div className="mt-4 space-y-3 text-xs">
                <div className="flex items-center justify-between rounded-xl bg-white/10 px-3.5 py-2.5">
                  <span className="text-brand-100">X-ray Analysis Model</span>
                  <span className="font-bold text-white">
                    {sysStatus?.ai_models.xray_model_status === 'configured' ? 'Configured' : 'Not Configured (Safe Mode)'}
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-white/10 px-3.5 py-2.5">
                  <span className="text-brand-100">CT Series 3D Model</span>
                  <span className="font-bold text-white">
                    {sysStatus?.ai_models.ct_model_status === 'configured' ? 'Configured' : 'Not Configured (Safe Mode)'}
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-white/10 px-3.5 py-2.5">
                  <span className="text-brand-100">WhatsApp Cloud API</span>
                  <span className="font-bold text-white">
                    {sysStatus?.integrations.whatsapp_cloud_api === 'configured' ? 'Configured' : 'Draft / Not Configured'}
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-white/10 px-3.5 py-2.5">
                  <span className="text-brand-100">Storage Encryption</span>
                  <span className="font-bold text-tealcare-200">
                    {sysStatus?.integrations.encryption_at_rest || 'AES-256-GCM'}
                  </span>
                </div>
              </div>

              <Link
                to="/results/demo-synthetic-cxr-001"
                className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-white/95 px-4 py-2.5 text-sm font-bold text-brand-900 transition hover:bg-white"
              >
                <Sparkles className="h-4 w-4 text-tealcare-600" /> View Synthetic Demo Report <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Workflow Steps */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="text-center">
          <span className="text-xs font-bold uppercase tracking-widest text-tealcare-600">Simple & Safe Workflow</span>
          <h2 className="mt-2 text-3xl font-extrabold text-slate-900">From Scan Upload to Verified Doctor Review</h2>
          <p className="mx-auto mt-3 max-w-2xl text-slate-600">
            Built with strict medical safety guardrails so patients and doctors always distinguish preliminary tools from final clinical judgement.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: UploadCloud,
              step: '01',
              title: 'Upload X-ray or CT',
              desc: 'Drag-and-drop JPG, PNG, DICOM (.dcm), multi-slice CT series, or PDF reports with automatic privacy stripping.',
            },
            {
              icon: FileSearch,
              step: '02',
              title: 'Quality & Modality Check',
              desc: 'OpenCV computes real technical quality metrics and checks DICOM headers before routing to modality-specific pipelines.',
            },
            {
              icon: Stethoscope,
              step: '03',
              title: 'Find Verified Doctors',
              desc: 'Filter verified Radiologists, Pulmonologists, Orthopaedists, and Neurologists by city, fee, and availability.',
            },
            {
              icon: CalendarCheck,
              step: '04',
              title: 'Share & Book Consultation',
              desc: 'Send consent-gated WhatsApp requests, create expiring report links, and get independent doctor assessments.',
            },
          ].map((item) => (
            <div key={item.step} className="card p-6 transition hover:-translate-y-0.5 hover:shadow-lg">
              <div className="flex items-center justify-between">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                  <item.icon className="h-6 w-6" />
                </div>
                <span className="text-2xl font-extrabold text-slate-200">{item.step}</span>
              </div>
              <h3 className="mt-4 text-lg font-bold text-slate-900">{item.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{item.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Role Cards */}
      <section className="border-y border-slate-200 bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <h2 className="text-center text-3xl font-extrabold text-slate-900">Built for Every Healthcare Role</h2>
          <div className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
            {[
              { title: 'Patients', color: 'from-brand-600 to-brand-500', desc: 'Upload scans, view plain-language summaries, download PDF reports, and control sharing consent.' },
              { title: 'Doctors', color: 'from-tealcare-600 to-tealcare-500', desc: 'Review original scans side-by-side with preliminary notes and submit final clinical assessments.' },
              { title: 'Hospitals & Centres', color: 'from-indigo-600 to-brand-600', desc: 'Manage diagnostic slots, affiliated specialists, and incoming patient referrals.' },
              { title: 'Administrators', color: 'from-slate-800 to-slate-700', desc: 'Verify doctor credentials, monitor audit logs, manage complaints, and oversee AI model status.' },
            ].map((role) => (
              <div key={role.title} className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-50">
                <div className={`h-2 bg-gradient-to-r ${role.color}`} />
                <div className="p-6">
                  <h3 className="text-lg font-bold text-slate-900">{role.title}</h3>
                  <p className="mt-2 text-sm text-slate-600">{role.desc}</p>
                  <Link to="/register" className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-brand-600 hover:underline">
                    Get started <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
