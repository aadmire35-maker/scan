import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CalendarCheck, MapPin, MessageCircle, Search, Stethoscope, Video, Building2 } from 'lucide-react';
import { apiFetch } from '../lib/api';
import type { Doctor } from '../types';
import { VerifiedDoctorBadge } from '../components/StatusBadge';
import { WhatsAppModal } from '../components/WhatsAppModal';

const SPECIALIZATIONS = [
  'All',
  'Radiologist',
  'Pulmonologist',
  'Orthopaedic Specialist',
  'Neurologist',
  'Neurosurgeon',
  'Cardiologist',
  'General Physician',
];

const CITIES = ['All', 'Bengaluru', 'Mumbai', 'Delhi', 'Chennai', 'Pune'];

export function FindDoctorsPage() {
  const [params] = useSearchParams();
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [q, setQ] = useState('');
  const [specialization, setSpecialization] = useState(params.get('specialization') || 'All');
  const [city, setCity] = useState('All');
  const [maxFee, setMaxFee] = useState('');
  const [onlineOnly, setOnlineOnly] = useState(false);
  const [offlineOnly, setOfflineOnly] = useState(false);
  const [verifiedOnly, setVerifiedOnly] = useState(true);
  const [loading, setLoading] = useState(true);
  const [waDoctor, setWaDoctor] = useState<Doctor | null>(null);

  const loadDoctors = () => {
    setLoading(true);
    const sp = new URLSearchParams();
    if (q.trim()) sp.set('q', q.trim());
    if (specialization !== 'All') sp.set('specialization', specialization);
    if (city !== 'All') sp.set('city', city);
    if (maxFee) sp.set('max_fee', maxFee);
    if (onlineOnly) sp.set('online', 'true');
    if (offlineOnly) sp.set('offline', 'true');
    sp.set('verified_only', String(verifiedOnly));

    apiFetch<Doctor[]>(`/api/doctors?${sp.toString()}`)
      .then(setDoctors)
      .catch(() => setDoctors([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDoctors();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [specialization, city, onlineOnly, offlineOnly, verifiedOnly]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6">
      <div>
        <span className="text-xs font-bold uppercase tracking-widest text-tealcare-600">Specialist Network</span>
        <h1 className="mt-1 text-3xl font-extrabold text-slate-900">Find Qualified Doctors</h1>
        <p className="mt-1 text-sm text-slate-600">
          Connect with verified Radiologists and specialists to review your original X-ray or CT scan images.
        </p>
      </div>

      {/* Filter Bar */}
      <div className="card mt-6 p-5">
        <div className="grid gap-3 md:grid-cols-5">
          <div className="md:col-span-2">
            <label className="label">Search Name / Hospital</label>
            <div className="relative">
              <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
              <input
                className="input pl-9"
                placeholder="e.g., Meera Nair or Metro Heart"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && loadDoctors()}
              />
            </div>
          </div>
          <div>
            <label className="label">Specialization</label>
            <select className="input" value={specialization} onChange={(e) => setSpecialization(e.target.value)}>
              {SPECIALIZATIONS.map((s) => <option key={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <label className="label">City</label>
            <select className="input" value={city} onChange={(e) => setCity(e.target.value)}>
              {CITIES.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Max Fee (INR)</label>
            <div className="flex gap-2">
              <input type="number" className="input" placeholder="1200" value={maxFee} onChange={(e) => setMaxFee(e.target.value)} />
              <button onClick={loadDoctors} className="btn-primary px-3">Go</button>
            </div>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-5 text-xs font-medium text-slate-700">
          <label className="flex cursor-pointer items-center gap-2">
            <input type="checkbox" checked={verifiedOnly} onChange={(e) => setVerifiedOnly(e.target.checked)} className="h-4 w-4 rounded" />
            Verified doctors only
          </label>
          <label className="flex cursor-pointer items-center gap-2">
            <input type="checkbox" checked={onlineOnly} onChange={(e) => setOnlineOnly(e.target.checked)} className="h-4 w-4 rounded" />
            Online consultation
          </label>
          <label className="flex cursor-pointer items-center gap-2">
            <input type="checkbox" checked={offlineOnly} onChange={(e) => setOfflineOnly(e.target.checked)} className="h-4 w-4 rounded" />
            Offline / In-person
          </label>
        </div>
      </div>

      {/* Results */}
      {loading ? (
        <div className="py-16 text-center text-slate-500">Loading doctors...</div>
      ) : doctors.length === 0 ? (
        <div className="card mt-6 p-12 text-center text-slate-600">
          No doctors match your selected filters. Try clearing city or fee limits.
        </div>
      ) : (
        <div className="mt-6 grid gap-5 md:grid-cols-2">
          {doctors.map((doc) => (
            <div key={doc.id} className="card flex flex-col justify-between p-6 transition hover:shadow-lg">
              <div>
                <div className="flex items-start gap-4">
                  <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-100 to-tealcare-100 text-xl font-extrabold text-brand-800">
                    {doc.full_name.replace('Dr. ', '').slice(0, 2).toUpperCase()}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <Link to={`/doctors/${doc.id}`} className="text-lg font-bold text-slate-900 hover:text-brand-600">
                        {doc.full_name}
                      </Link>
                      <VerifiedDoctorBadge status={doc.verification_status} />
                    </div>
                    <div className="mt-0.5 flex items-center gap-1.5 text-sm font-semibold text-tealcare-700">
                      <Stethoscope className="h-4 w-4" /> {doc.specialization}
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">{doc.qualifications} • {doc.experience_years} yrs exp.</p>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap gap-3 text-xs text-slate-600">
                  <span className="inline-flex items-center gap-1"><Building2 className="h-3.5 w-3.5 text-slate-400" /> {doc.hospital_name}</span>
                  <span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5 text-slate-400" /> {doc.city}</span>
                  {doc.online_consultation && <span className="badge bg-brand-50 text-brand-700"><Video className="h-3 w-3" /> Online</span>}
                  {doc.offline_consultation && <span className="badge bg-slate-100 text-slate-700">In-person</span>}
                </div>
              </div>

              <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                <div>
                  <div className="text-[10px] font-semibold uppercase text-slate-500">Consultation Fee</div>
                  <div className="text-lg font-extrabold text-slate-900">₹{doc.consultation_fee}</div>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => setWaDoctor(doc)}
                    className="btn-secondary border-emerald-200 px-3 py-2 text-xs text-emerald-700 hover:bg-emerald-50"
                  >
                    <MessageCircle className="h-4 w-4" /> WhatsApp
                  </button>
                  <Link to={`/book/${doc.id}`} className="btn-primary px-4 py-2 text-xs">
                    <CalendarCheck className="h-4 w-4" /> Book Now
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {waDoctor && <WhatsAppModal doctor={waDoctor} onClose={() => setWaDoctor(null)} />}
    </div>
  );
}
