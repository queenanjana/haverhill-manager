import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router";

import { startSignIn, type User } from "../api/auth";
import { ApiError } from "../api/client";
import { CodeForm } from "../components/CodeForm";
import { Layout } from "../components/Layout";
import { useCodeStep } from "../hooks/useCodeStep";
import { useCurrentUser, useSetCurrentUser } from "../hooks/useCurrentUser";
import { DEFAULT_TIMEZONE } from "../utils/datetime";

export function SignIn() {
  const { user } = useCurrentUser();
  const setUser = useSetCurrentUser();
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const done = (signedIn: User) => {
    setUser(signedIn);
    navigate("/", { replace: true });
  };
  const step = useCodeStep(done);

  if (user) return <Navigate to="/" replace />;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    step.setBusy(true);
    step.setError(null);
    try {
      const result = await startSignIn(identifier, password);
      if (result.kind === "signed-in") done(result.user);
      else step.setChallenge(result.challenge);
    } catch (e) {
      step.setError(e instanceof ApiError ? e.message : "Something went wrong. Try again.");
    } finally {
      step.setBusy(false);
    }
  };

  return (
    <Layout title="Sign in">
      {step.challenge ? (
        <CodeForm
          challenge={step.challenge}
          timeZone={DEFAULT_TIMEZONE}
          busy={step.busy}
          error={step.error}
          showTrustToggle
          onSubmit={step.submit}
          onResend={step.resend}
        />
      ) : (
        <form onSubmit={submit} className="stack" aria-label="Sign in">
          <label>
            Email or mobile number
            <input
              name="identifier"
              autoComplete="username"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          {step.error && (
            <p role="alert" className="error">
              {step.error}
            </p>
          )}
          <button type="submit" disabled={step.busy}>
            {step.busy ? "Signing in…" : "Sign in"}
          </button>
          <Link to="/password-reset">Forgot your password?</Link>
        </form>
      )}
    </Layout>
  );
}
