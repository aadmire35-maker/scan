export function PrivacyPolicyPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">Privacy Policy</h1>
      <p className="mt-2 text-xs text-slate-500">Aligned with India's Digital Personal Data Protection (DPDP) principles — Demo/Development Build</p>
      <div className="card mt-6 space-y-5 p-8 text-sm leading-relaxed text-slate-700">
        <section>
          <h2 className="text-lg font-bold text-slate-900">1. Data We Collect & Encryption</h2>
          <p className="mt-1">We collect account details, optional medical history entries, uploaded imaging files, and appointment requests solely to provide platform functionality. Uploaded medical files are encrypted at rest using AES-256-GCM inside private storage.</p>
        </section>
        <section>
          <h2 className="text-lg font-bold text-slate-900">2. DICOM De-identification</h2>
          <p className="mt-1">Sensitive DICOM metadata tags including PatientName, PatientID, PatientBirthDate, and InstitutionName are stripped during header parsing and excluded from preliminary report summaries.</p>
        </section>
        <section>
          <h2 className="text-lg font-bold text-slate-900">3. Explicit Consent & Report Sharing</h2>
          <p className="mt-1">MediScan AI never shares medical records with doctors or sends WhatsApp messages automatically. Every share link requires explicit patient consent, expires automatically, and can be revoked at any time from your Patient Dashboard.</p>
        </section>
        <section>
          <h2 className="text-lg font-bold text-slate-900">4. AI Model Training Opt-In</h2>
          <p className="mt-1">Patient medical images are NOT used for AI model training by default. Consent settings are disabled by default and recorded in an immutable consent log.</p>
        </section>
        <section>
          <h2 className="text-lg font-bold text-slate-900">5. Audit Logs & Access Controls</h2>
          <p className="mt-1">Role-based access control (Patient, Doctor, Hospital, Administrator) protects every endpoint. Report downloads, shares, logins, and doctor reviews generate audit log entries for security monitoring.</p>
        </section>
      </div>
    </div>
  );
}

export function TermsPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">Terms & Conditions</h1>
      <div className="card mt-6 space-y-5 p-8 text-sm leading-relaxed text-slate-700">
        <section>
          <h2 className="text-lg font-bold text-slate-900">1. Platform Purpose</h2>
          <p className="mt-1">MediScan AI provides workflow tools for organizing medical images, viewing preliminary decision-support information when validated models are configured, and connecting with healthcare professionals.</p>
        </section>
        <section>
          <h2 className="text-lg font-bold text-slate-900">2. Doctor Verification</h2>
          <p className="mt-1">Doctors must complete credential verification by a platform administrator before their profile is displayed as verified. Verification badges in this demo environment represent synthetic test records.</p>
        </section>
        <section>
          <h2 className="text-lg font-bold text-slate-900">3. Responsible Use & Appointments</h2>
          <p className="mt-1">Users must only upload medical records they are legally authorized to share. Appointment requests are subject to doctor confirmation and hospital availability.</p>
        </section>
        <section>
          <h2 className="text-lg font-bold text-slate-900">4. Regulatory Notice</h2>
          <p className="mt-1">Before deployment for real patient clinical decision-making, MediScan AI and any integrated AI models must undergo appropriate clinical validation and regulatory review under applicable healthcare laws.</p>
        </section>
      </div>
    </div>
  );
}

export function MedicalDisclaimerPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">Medical Disclaimer</h1>
      <div className="mt-6 rounded-2xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-950">
        <strong>CRITICAL NOTICE:</strong> MediScan AI is NOT a medical device and does NOT provide medical diagnoses, prescriptions, or treatment plans. Always consult a qualified physician or radiologist.
      </div>
      <div className="card mt-6 space-y-4 p-8 text-sm leading-relaxed text-slate-700">
        <p>• <strong>Preliminary Only:</strong> Any automated analysis output is strictly preliminary and requires confirmation by an appropriately licensed healthcare professional reviewing the original full-resolution imaging.</p>
        <p>• <strong>No False Reassurance:</strong> The absence of flagged abnormalities does NOT rule out serious medical conditions. False negatives can occur.</p>
        <p>• <strong>Never Alter Medication:</strong> Never start, modify, or discontinue any prescribed medication based on platform outputs.</p>
        <p>• <strong>Emergencies:</strong> If you experience severe chest pain, breathing difficulty, sudden weakness, confusion, bleeding, or major trauma, seek immediate emergency medical care (dial <strong>108 / 112</strong> in India).</p>
        <p>• <strong>Honest Model Availability:</strong> When validated AI model weights are not loaded, the platform displays an explicit unavailable/not-configured status instead of fabricating findings.</p>
      </div>
    </div>
  );
}
