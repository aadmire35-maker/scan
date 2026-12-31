import { Link } from 'react-router-dom';
import { CalendarCheck, FileText, MessageCircle, Search, ShieldCheck, UploadCloud } from 'lucide-react';

export function HowItWorksPage() {
  const steps = [
    {
      num: '1',
      icon: UploadCloud,
      title: 'Upload Medical Image or CT Series',
      body: 'Choose JPG, JPEG, PNG, DICOM (.dcm), or PDF files via drag-and-drop, file browser, or mobile camera. Multiple slices uploaded together are grouped as a CT series.',
    },
    {
      num: '2',
      icon: ShieldCheck,
      title: 'Validation, De-identification & Encryption',
      body: 'Magic-byte validation blocks spoofed files. Sensitive DICOM patient tags are stripped. Files are encrypted with AES-256-GCM before being saved to private storage.',
    },
    {
      num: '3',
      icon: FileText,
      title: 'Modality, Quality & Safe Preliminary Pipeline',
      body: 'OpenCV evaluates resolution, contrast, exposure clipping, and sharpness. Modality-specific PyTorch/MONAI adapters run only when validated weights are configured — otherwise you see an honest "Not Configured" status.',
    },
    {
      num: '4',
      icon: Search,
      title: 'Discover Relevant Verified Specialists',
      body: 'Review non-diagnostic specialty suggestions (e.g., Pulmonologist / Radiologist for chest scans) and filter verified doctors by city, hospital, fee, and availability.',
    },
    {
      num: '5',
      icon: MessageCircle,
      title: 'Consent-Gated WhatsApp & Secure Share Links',
      body: 'Generate time-limited, revocable report links and send consultation requests through the official WhatsApp Business Cloud API (or a privacy-safe manual draft) only after giving explicit consent.',
    },
    {
      num: '6',
      icon: CalendarCheck,
      title: 'Appointment & Independent Doctor Review',
      body: 'Track unique appointment IDs (MS-YYYY-XXXX). Your doctor views the original scan alongside preliminary summaries and adds an independent final clinical assessment.',
    },
  ];

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6">
      <div className="text-center">
        <span className="text-xs font-bold uppercase tracking-widest text-tealcare-600">Step-by-Step Guide</span>
        <h1 className="mt-2 text-4xl font-extrabold text-slate-900">How MediScan AI Works</h1>
      </div>

      <div className="mt-10 space-y-5">
        {steps.map((s) => (
          <div key={s.num} className="card flex flex-col gap-4 p-6 sm:flex-row sm:items-start">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-600 to-tealcare-600 text-lg font-extrabold text-white">
              {s.num}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <s.icon className="h-5 w-5 text-brand-600" />
                <h3 className="text-lg font-bold text-slate-900">{s.title}</h3>
              </div>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{s.body}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-10 flex justify-center gap-3">
        <Link to="/upload" className="btn-primary">Upload Your First Scan</Link>
        <Link to="/doctors" className="btn-secondary">Browse Verified Doctors</Link>
      </div>
    </div>
  );
}
