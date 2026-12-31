import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Building2, CalendarCheck, Clock, MapPin, MessageCircle, Phone, Stethoscope, Video } from 'lucide-react';
import { apiFetch } from '../lib/api';
import type { Doctor } from '../types';
import { VerifiedDoctorBadge } from '../components/StatusBadge';
import { WhatsAppModal } from '../components/WhatsAppModal';

export function DoctorProfilePage() {
  const { doctorId } = useParams();
  const [doctor, setDoctor] = useState<Doctor | null>(null);
  const [showWa, setShowWa] = useState(false);

  useEffect(() => {
    if (doctorId) {
      apiFetch<Doctor>(`/api/doctors/${doctorId}`).then(setDoctor).catch(() => {});
    }
  }, [doctorId]);

  if (!doctor) return <div className="py-16 text-center text-slate-500">Loading doctor profile...</div>;

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <div className="card p-6 sm:p-8">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-start">
          <div className="flex h-24 w-24 shrink-0 items-center justify-center rounded-3xl bg-gradient-to-br from-brand-600 to-tealcare-600 text-3xl font-extrabold text-white shadow-md">
            {doctor.full_name.replace('Dr. ', '').slice(0, 2).toUpperCase()}
          </div>
          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-3xl font-extrabold text-slate-900">{doctor.full_name}</h1>
              <VerifiedDoctorBadge status={doctor.verification_status} />
            </div>
            <p className="mt-1 flex items-center gap-1.5 text-base font-semibold text-tealcare-700">
              <Stethoscope className="h-4 w-4" /> {doctor.specialization}
            </p>
            <p className="mt-1 text-sm text-slate-600">{doctor.qualifications} • {doctor.experience_years} years experience</p>
            {doctor.registration_number && (
              <p className="mt-1 text-xs text-slate-500">Registration No.: {doctor.registration_number}</p>
            )}
            <div className="mt-4 flex flex-wrap gap-4 text-sm text-slate-700">
              <span className="inline-flex items-center gap-1.5"><Building2 className="h-4 w-4 text-brand-600" /> {doctor.hospital_name}</span>
              <span className="inline-flex items-center gap-1.5"><MapPin className="h-4 w-4 text-brand-600" /> {doctor.city}</span>
              {doctor.phone && <span className="inline-flex items-center gap-1.5"><Phone className="h-4 w-4 text-brand-600" /> {doctor.phone}</span>}
            </div>
          </div>
          <div className="shrink-0 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-center">
            <div className="text-xs font-semibold uppercase text-slate-500">Consultation Fee</div>
            <div className="mt-1 text-2xl font-extrabold text-slate-900">₹{doctor.consultation_fee}</div>
            <div className="mt-2 flex justify-center gap-2 text-[11px] font-semibold text-brand-700">
              {doctor.online_consultation && <span className="inline-flex items-center gap-1"><Video className="h-3 w-3" /> Online</span>}
              {doctor.offline_consultation && <span>• In-person</span>}
            </div>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap gap-3 border-y border-slate-100 py-5">
          <Link to={`/book/${doctor.id}`} className="btn-primary">
            <CalendarCheck className="h-4 w-4" /> Book Appointment
          </Link>
          <button onClick={() => setShowWa(true)} className="btn-teal bg-emerald-600 hover:bg-emerald-700">
            <MessageCircle className="h-4 w-4" /> Request Consultation on WhatsApp
          </button>
        </div>

        <div className="mt-6 grid gap-6 md:grid-cols-2">
          <div>
            <h2 className="text-base font-bold text-slate-900">About</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">{doctor.bio || 'Specialist available for clinical review of X-ray and CT imaging.'}</p>
            <p className="mt-3 text-xs text-slate-500"><strong>Languages:</strong> {doctor.languages}</p>
          </div>
          <div>
            <h2 className="flex items-center gap-1.5 text-base font-bold text-slate-900">
              <Clock className="h-4 w-4 text-brand-600" /> Available Timings
            </h2>
            <div className="mt-2 space-y-2">
              {doctor.availability.map((av) => (
                <div key={av.day} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 px-3.5 py-2 text-xs">
                  <span className="font-bold text-slate-800">{av.day}</span>
                  <div className="flex flex-wrap gap-1.5">
                    {av.slots.map((slot) => (
                      <span key={slot} className="rounded-md border border-brand-200 bg-white px-2 py-0.5 font-medium text-brand-700">
                        {slot}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {showWa && <WhatsAppModal doctor={doctor} onClose={() => setShowWa(false)} />}
    </div>
  );
}
