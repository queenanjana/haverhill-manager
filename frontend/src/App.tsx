import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router";

import { AcceptInvitation } from "./pages/AcceptInvitation";
import { AdminInvitations } from "./pages/AdminInvitations";
import { ConsolePlaceholder } from "./pages/console/ConsoleLayout";
import { ConsoleMembers } from "./pages/console/ConsoleMembers";
import { ConsoleSchedules } from "./pages/console/ConsoleSchedules";
import { ItemPage } from "./pages/ItemPage";
import { Calendar } from "./pages/Calendar";
import { Dashboard } from "./pages/Dashboard";
import { MyAccount } from "./pages/MyAccount";
import { NotificationSettings } from "./pages/NotificationSettings";
import { OccurrencePage } from "./pages/OccurrencePage";
import { PracticeLog } from "./pages/PracticeLog";
import { PasswordReset } from "./pages/PasswordReset";
import { QuickAdd } from "./pages/QuickAdd";
import { ConsoleReports, Reports } from "./pages/Reports";
import { SignIn } from "./pages/SignIn";
import { AdminAudit } from "./pages/system/AdminAudit";
import { AdminBackups } from "./pages/system/AdminBackups";
import { AdminDeliveries } from "./pages/system/AdminDeliveries";
import { AdminSettings } from "./pages/system/AdminSettings";
import { AdminUsers } from "./pages/system/AdminUsers";
import { Today } from "./pages/Today";

const queryClient = new QueryClient();

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/sign-in" element={<SignIn />} />
          <Route path="/invite/:token" element={<AcceptInvitation />} />
          <Route path="/password-reset" element={<PasswordReset />} />
          <Route path="/account" element={<MyAccount />} />
          <Route path="/account/notifications" element={<NotificationSettings />} />
          <Route path="/occurrences/:occurrenceId" element={<OccurrencePage />} />
          <Route path="/add" element={<QuickAdd />} />
          <Route path="/calendar" element={<Calendar />} />
          <Route path="/practice" element={<PracticeLog />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/items/:itemId" element={<ItemPage />} />
          <Route path="/console" element={<Navigate to="/console/schedules" replace />} />
          <Route path="/console/members" element={<ConsoleMembers />} />
          <Route path="/console/schedules" element={<ConsoleSchedules />} />
          <Route
            path="/console/rewards"
            element={
              <ConsolePlaceholder title="Rewards" text="Points and rewards are coming in a later update." />
            }
          />
          <Route path="/console/reports" element={<ConsoleReports />} />
          <Route path="/console/system" element={<AdminInvitations />} />
          <Route path="/console/system/users" element={<AdminUsers />} />
          <Route path="/console/system/settings" element={<AdminSettings />} />
          <Route path="/console/system/audit" element={<AdminAudit />} />
          <Route path="/console/system/deliveries" element={<AdminDeliveries />} />
          <Route path="/console/system/backups" element={<AdminBackups />} />
          <Route path="/admin/invitations" element={<Navigate to="/console/system" replace />} />
          <Route path="*" element={<Today />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
