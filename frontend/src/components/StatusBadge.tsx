import { AlertCircle, CheckCircle2, Clock, FlaskConical, Info, ShieldCheck, XCircle } from 'lucide-react';

export function ModelStatusBadge({ status }: { status: string }) {
  switch (status) {
    case 'completed_validated':
      return (
        <span className="badge bg-tealcare-50 text-tealcare-800 border border-tealcare-200">
          <CheckCircle2 className="h-3.5 w-3.5" /> Model Ran (Preliminary)
        </span>
      );
    case 'synthetic_demo':
      return (
        <span className="badge bg-amber-50 text-amber-800 border border-amber-200">
          <FlaskConical className="h-3.5 w-3.5" /> Synthetic Educational Demo
        </span>
      );
    case 'not_configured':
      return (
        <span className="badge bg-slate-100 text-slate-700 border border-slate-300">
          <Info className="h-3.5 w-3.5" /> AI Model Not Configured
        </span>
      );
    case 'unsupported_image':
      return (
        <span className="badge bg-rose-50 text-rose-800 border border-rose-200">
          <XCircle className="h-3.5 w-3.5" /> Unsupported / Non-Medical
        </span>
      );
    case 'insufficient_quality':
      return (
        <span className="badge bg-orange-50 text-orange-800 border border-orange-200">
          <AlertCircle className="h-3.5 w-3.5" /> Insufficient Quality
        </span>
      );
    default:
      return <span className="badge bg-slate-100 text-slate-700">{status}</span>;
  }
}

export function AppointmentStatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    Pending: 'bg-amber-50 text-amber-800 border-amber-200',
    Confirmed: 'bg-tealcare-50 text-tealcare-800 border-tealcare-200',
    Rescheduled: 'bg-brand-50 text-brand-800 border-brand-200',
    Completed: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    Cancelled: 'bg-rose-50 text-rose-800 border-rose-200',
  };
  return (
    <span className={`badge border ${styles[status] || 'bg-slate-100 text-slate-700 border-slate-200'}`}>
      <Clock className="h-3 w-3" /> {status}
    </span>
  );
}

export function VerifiedDoctorBadge({ status }: { status: string }) {
  if (status === 'verified') {
    return (
      <span className="badge bg-tealcare-50 text-tealcare-800 border border-tealcare-200">
        <ShieldCheck className="h-3.5 w-3.5" /> Verified Doctor
      </span>
    );
  }
  if (status === 'rejected') {
    return (
      <span className="badge bg-rose-50 text-rose-800 border border-rose-200">
        <XCircle className="h-3.5 w-3.5" /> Verification Declined
      </span>
    );
  }
  return (
    <span className="badge bg-amber-50 text-amber-800 border border-amber-200">
      <Clock className="h-3.5 w-3.5" /> Verification Pending
    </span>
  );
}
