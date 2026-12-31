import { AlertTriangle, ShieldAlert } from 'lucide-react';

export function DisclaimerBanner({ compact = false }: { compact?: boolean }) {
  if (compact) {
    return (
      <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
        <p>
          <strong>Preliminary Decision-Support Only:</strong> MediScan AI does not provide confirmed medical diagnoses. Always review original scans with a qualified doctor or radiologist.
        </p>
      </div>
    );
  }

  return (
    <div className="border-b border-amber-200/80 bg-gradient-to-r from-amber-50 via-orange-50/60 to-amber-50">
      <div className="mx-auto flex max-w-7xl items-center gap-2.5 px-4 py-2 text-xs text-amber-950 sm:px-6">
        <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
        <p className="leading-snug">
          <strong>Clinical Decision-Support Notice:</strong> AI outputs are preliminary and NOT a substitute for a qualified doctor. In a medical emergency, seek immediate hospital care or dial <strong>108 / 112</strong>.
        </p>
      </div>
    </div>
  );
}
