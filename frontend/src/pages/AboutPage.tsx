import { Link } from 'react-router-dom';
import { Lock, ShieldAlert, Stethoscope, Cpu } from 'lucide-react';

export function AboutPage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6">
      <div className="text-center">
        <span className="text-xs font-bold uppercase tracking-widest text-tealcare-600">About MediScan AI</span>
        <h1 className="mt-2 text-4xl font-extrabold text-slate-900">Transparent Medical Imaging Assistance</h1>
        <p className="mx-auto mt-4 max-w-2xl text-lg text-slate-600">
          MediScan AI helps patients organize X-ray and CT imaging, understand technical quality and preliminary observations, and securely connect with verified doctors.
        </p>
      </div>

      <div className="mt-12 grid gap-6 md:grid-cols-2">
        {[
          {
            icon: Cpu,
            title: 'Modular, Modality-Safe AI Architecture',
            text: '12 separate backend modules handle upload validation, DICOM parsing, modality classification, OpenCV quality scoring, anatomy routing, X-ray and CT adapters, uncertainty handling, PDF generation, and doctor discovery. A chest X-ray model is never applied to CT slices.',
          },
          {
            icon: ShieldAlert,
            title: 'Zero Fabricated Diagnoses',
            text: 'If clinically validated AI model weights are not configured on the server, MediScan AI explicitly displays a "Model Not Configured" status rather than inventing findings or confidence percentages.',
          },
          {
            icon: Lock,
            title: 'Privacy by Design',
            text: 'Medical uploads are encrypted at rest with AES-256-GCM. Sensitive DICOM tags (PatientName, PatientID, DOB, Institution) are stripped automatically, and report sharing requires explicit consent with time-limited revocable tokens.',
          },
          {
            icon: Stethoscope,
            title: 'Clinician Always in Charge',
            text: 'Independent doctor observations and final clinical assessments are stored and displayed separately from preliminary AI outputs. Patients can share original images directly with verified specialists.',
          },
        ].map((item) => (
          <div key={item.title} className="card p-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <item.icon className="h-5 w-5" />
            </div>
            <h3 className="mt-4 text-lg font-bold text-slate-900">{item.title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">{item.text}</p>
          </div>
        ))}
      </div>

      <div className="mt-10 card bg-brand-900 p-8 text-center text-white">
        <h2 className="text-2xl font-bold">Ready to explore the workflow?</h2>
        <p className="mt-2 text-sm text-brand-100">Upload a test scan or open our clearly labelled synthetic educational demo report.</p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link to="/upload" className="btn-teal">Upload My Scan</Link>
          <Link to="/results/demo-synthetic-cxr-001" className="btn-secondary border-white/30 bg-white/10 text-white hover:bg-white/20">
            Open Synthetic Demo
          </Link>
        </div>
      </div>
    </div>
  );
}
