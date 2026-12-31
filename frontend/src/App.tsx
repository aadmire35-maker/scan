import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Navbar } from './components/Navbar';
import { Footer } from './components/Footer';
import { DisclaimerBanner } from './components/DisclaimerBanner';

import { HomePage } from './pages/HomePage';
import { AboutPage } from './pages/AboutPage';
import { HowItWorksPage } from './pages/HowItWorksPage';
import { ContactPage } from './pages/ContactPage';
import { MedicalDisclaimerPage, PrivacyPolicyPage, TermsPage } from './pages/LegalPages';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { UploadScanPage } from './pages/UploadScanPage';
import { AnalysisResultsPage } from './pages/AnalysisResultsPage';
import { MedicalReportPage } from './pages/MedicalReportPage';
import { FindDoctorsPage } from './pages/FindDoctorsPage';
import { DoctorProfilePage } from './pages/DoctorProfilePage';
import { BookAppointmentPage } from './pages/BookAppointmentPage';
import { PatientDashboard } from './pages/PatientDashboard';
import { DoctorDashboard } from './pages/DoctorDashboard';
import { HospitalDashboard } from './pages/HospitalDashboard';
import { AdminDashboard } from './pages/AdminDashboard';

function ProtectedRoute({ children, role }: { children: React.ReactNode; role?: string }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="py-20 text-center text-slate-500">Checking session...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (role && user.role !== role) return <Navigate to="/" replace />;
  return <>{children}</>;
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="flex min-h-screen flex-col bg-slate-50">
          <DisclaimerBanner />
          <Navbar />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/about" element={<AboutPage />} />
              <Route path="/how-it-works" element={<HowItWorksPage />} />
              <Route path="/contact" element={<ContactPage />} />
              <Route path="/privacy" element={<PrivacyPolicyPage />} />
              <Route path="/terms" element={<TermsPage />} />
              <Route path="/medical-disclaimer" element={<MedicalDisclaimerPage />} />

              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              <Route path="/upload" element={<UploadScanPage />} />
              <Route path="/results" element={<Navigate to="/results/demo-synthetic-cxr-001" replace />} />
              <Route path="/results/:scanId" element={<AnalysisResultsPage />} />
              <Route path="/reports/:scanId" element={<MedicalReportPage />} />

              <Route path="/doctors" element={<FindDoctorsPage />} />
              <Route path="/doctors/:doctorId" element={<DoctorProfilePage />} />
              <Route path="/book" element={<BookAppointmentPage />} />
              <Route path="/book/:doctorId" element={<BookAppointmentPage />} />

              <Route
                path="/dashboard/patient"
                element={<ProtectedRoute role="patient"><PatientDashboard /></ProtectedRoute>}
              />
              <Route
                path="/dashboard/doctor"
                element={<ProtectedRoute role="doctor"><DoctorDashboard /></ProtectedRoute>}
              />
              <Route
                path="/dashboard/hospital"
                element={<ProtectedRoute role="hospital"><HospitalDashboard /></ProtectedRoute>}
              />
              <Route
                path="/dashboard/admin"
                element={<ProtectedRoute role="admin"><AdminDashboard /></ProtectedRoute>}
              />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
          <Footer />
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
