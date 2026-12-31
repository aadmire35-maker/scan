import { Link } from 'react-router-dom';
import { Activity, ShieldCheck } from 'lucide-react';

export function Footer() {
  return (
    <footer className="mt-16 border-t border-slate-200 bg-slate-900 text-slate-300">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="grid gap-8 md:grid-cols-4">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2.5 text-white">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-tealcare-500">
                <Activity className="h-5 w-5" />
              </div>
              <span className="text-lg font-extrabold">MediScan AI</span>
            </div>
            <p className="mt-3 max-w-md text-sm text-slate-400">
              An integrated medical imaging clinical decision-support and doctor connectivity platform. Designed for transparency, privacy, and safe patient education — never an autonomous diagnostic replacement.
            </p>
            <div className="mt-4 inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800/70 px-3 py-1.5 text-xs text-tealcare-300">
              <ShieldCheck className="h-4 w-4" /> AES-256-GCM Encrypted Medical Storage • DPDP-Aligned Consent
            </div>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">Platform</h4>
            <ul className="mt-3 space-y-2 text-sm">
              <li><Link to="/upload" className="hover:text-white">Upload Medical Image</Link></li>
              <li><Link to="/doctors" className="hover:text-white">Find Doctors</Link></li>
              <li><Link to="/book" className="hover:text-white">Book Consultation</Link></li>
              <li><Link to="/how-it-works" className="hover:text-white">How It Works</Link></li>
              <li><Link to="/about" className="hover:text-white">About MediScan AI</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">Safety & Legal</h4>
            <ul className="mt-3 space-y-2 text-sm">
              <li><Link to="/medical-disclaimer" className="hover:text-white">Medical Disclaimer</Link></li>
              <li><Link to="/privacy" className="hover:text-white">Privacy Policy</Link></li>
              <li><Link to="/terms" className="hover:text-white">Terms & Conditions</Link></li>
              <li><Link to="/contact" className="hover:text-white">Contact Us</Link></li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col justify-between gap-2 border-t border-slate-800 pt-6 text-xs text-slate-500 sm:flex-row">
          <p>© {new Date().getFullYear()} MediScan AI. Development build using synthetic/de-identified demo records.</p>
          <p>Emergency in India: dial 108 / 112 immediately.</p>
        </div>
      </div>
    </footer>
  );
}
