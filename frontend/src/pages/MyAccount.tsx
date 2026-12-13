import { ContactForm } from "../components/account/ContactForm";
import { PasswordForm } from "../components/account/PasswordForm";
import { ProfileForm } from "../components/account/ProfileForm";
import { TrustedDevices } from "../components/account/TrustedDevices";
import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";
import { displayZone } from "../utils/datetime";

/** REQ-010: manage my own account. */
export function MyAccount() {
  return (
    <RequireUser>
      {(user) => (
        <Layout title="My account" user={user}>
          <ProfileForm user={user} />
          <section className="stack" aria-label="Contact details">
            <h2>Contact details</h2>
            <ContactForm user={user} field="email" />
            <ContactForm user={user} field="phone_e164" />
          </section>
          <PasswordForm />
          <TrustedDevices zone={displayZone(user.timezone, user.household_timezone)} />
        </Layout>
      )}
    </RequireUser>
  );
}
