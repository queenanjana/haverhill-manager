import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router";

import { AcceptInvitation } from "./pages/AcceptInvitation";
import { AdminInvitations } from "./pages/AdminInvitations";
import { Home } from "./pages/Home";
import { MyAccount } from "./pages/MyAccount";
import { PasswordReset } from "./pages/PasswordReset";
import { SignIn } from "./pages/SignIn";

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
          <Route path="/admin/invitations" element={<AdminInvitations />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
