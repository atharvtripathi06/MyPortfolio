import { Link, Route, Routes } from "react-router-dom";
import { PatientLayout } from "@/components/layout/PatientLayout";
import { StaffLayout } from "@/components/layout/StaffLayout";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { Logo } from "@/components/brand/Logo";
import { Button } from "@/components/ui/Button";
import { WelcomePage } from "@/pages/patient/WelcomePage";
import { AssistantPage } from "@/pages/patient/AssistantPage";
import { StaffLoginPage } from "@/pages/staff/StaffLoginPage";
import { OverviewPage } from "@/pages/staff/OverviewPage";
import { AppointmentsPage } from "@/pages/staff/AppointmentsPage";
import { DoctorsPage } from "@/pages/staff/DoctorsPage";
import { EscalationsPage } from "@/pages/staff/EscalationsPage";
import { ConversationsPage } from "@/pages/staff/ConversationsPage";

function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-mist px-4 text-center">
      <Logo />
      <p className="font-display text-5xl font-extrabold tracking-tight text-navy-900">404</p>
      <p className="max-w-sm text-sm text-slate-500">
        That page does not exist. The reception desk is still open, though.
      </p>
      <Link to="/">
        <Button>Back to the welcome desk</Button>
      </Link>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route element={<PatientLayout />}>
        <Route index element={<WelcomePage />} />
        <Route path="/assistant" element={<AssistantPage />} />
      </Route>

      <Route path="/staff/login" element={<StaffLoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/staff" element={<StaffLayout />}>
          <Route index element={<OverviewPage />} />
          <Route path="appointments" element={<AppointmentsPage />} />
          <Route path="doctors" element={<DoctorsPage />} />
          <Route path="escalations" element={<EscalationsPage />} />
          <Route path="conversations" element={<ConversationsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
