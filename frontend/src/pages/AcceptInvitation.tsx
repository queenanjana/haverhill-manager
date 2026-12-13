import { useQuery } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router";

import { acceptLink, previewLink, type User } from "../api/auth";
import { ApiError } from "../api/client";
import { CodeForm } from "../components/CodeForm";
import { Layout } from "../components/Layout";
import { useCodeStep } from "../hooks/useCodeStep";
import { useSetCurrentUser } from "../hooks/useCurrentUser";
import { DEFAULT_TIMEZONE } from "../utils/datetime";

const ROLE_NAMES: Record<string, string> = {
  admin: "administrator",
  guardian: "parent",
  member: "family member",
};

export function AcceptInvitation() {
  const { token = "" } = useParams();
  const navigate = useNavigate();
  const setUser = useSetCurrentUser();
  const preview = useQuery({ queryKey: ["link", token], queryFn: () => previewLink(token), retry: false });
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [fieldError, setFieldError] = useState<string | undefined>();
  const step = useCodeStep((user: User) => {
    setUser(user);
    navigate("/", { replace: true });
  });

  if (preview.isPending) return <Layout title="Loading…">{null}</Layout>;
  if (preview.isError) {
    const gone = preview.error instanceof ApiError && preview.error.status === 410;
    return (
      <Layout title={gone ? "This link has expired" : "Link not found"}>
        <p>Ask the person who sent it for a new link.</p>
      </Layout>
    );
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    step.setBusy(true);
    step.setError(null);
    setFieldError(undefined);
    try {
      step.setChallenge(await acceptLink(token, displayName.trim(), password));
    } catch (e) {
      if (e instanceof ApiError) {
        setFieldError(e.fieldError("password"));
        step.setError(e.message);
      } else step.setError("Something went wrong. Try again.");
    } finally {
      step.setBusy(false);
    }
  };

  const info = preview.data;
  return (
    <Layout title={`Join ${info.household_name}`}>
      {step.challenge ? (
        <CodeForm
          challenge={step.challenge}
          timeZone={DEFAULT_TIMEZONE}
          busy={step.busy}
          error={step.error}
          showTrustToggle={false}
          onSubmit={step.submit}
          onResend={step.resend}
        />
      ) : (
        <form onSubmit={submit} className="stack" aria-label="Set your password">
          <p>
            You are joining as {ROLE_NAMES[info.role] ?? info.role}. We will send a code to{" "}
            <strong>{info.destination_hint}</strong>.
          </p>
          <label>
            Your name
            <input
              name="display_name"
              autoComplete="name"
              placeholder={info.display_name}
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
            />
          </label>
          <label>
            New password (at least 12 characters)
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              minLength={12}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          {(fieldError || step.error) && (
            <p role="alert" className="error">
              {fieldError ?? step.error}
            </p>
          )}
          <button type="submit" disabled={step.busy}>
            Continue
          </button>
        </form>
      )}
    </Layout>
  );
}
