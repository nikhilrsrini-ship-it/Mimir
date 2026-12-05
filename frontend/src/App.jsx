import { Route, Routes } from 'react-router-dom';
import Navbar from './components/Navbar.jsx';
import PatientCompanion from './pages/PatientCompanion.jsx';
import CaregiverDash from './pages/CaregiverDash.jsx';

export default function App() {
  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="mx-auto w-full max-w-6xl px-4 py-6">
        <Routes>
          <Route path="/" element={<PatientCompanion />} />
          <Route path="/caregiver" element={<CaregiverDash />} />
        </Routes>
      </main>
    </div>
  );
}
