import { useState } from "react";
import { authRequest } from "../auth/auth";
import "./Auth.css";

export default function Register({ onNavigate, onSuccess }) {
  const [form, setForm] = useState({
    name: "", email: "", password: "", confirmPassword: ""
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(event) {
    setForm((previous) => ({ ...previous, [event.target.name]: event.target.value }));
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      await authRequest("register", {
        name: form.name,
        email: form.email,
        password: form.password
      });
      onSuccess();
    } catch (err) {
      setError(err.message || "Unable to create your account. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-shell">
        <section className="auth-visual">
          <div className="auth-visual-brand">
            <span className="auth-visual-brand-mark">L</span>
            <span>LifeLens AI</span>
          </div>
          <div className="auth-visual-copy">
            <p className="auth-kicker">MAKE EVERY FOOD CHOICE COUNT</p>
            <h2>Know what is inside your food.</h2>
            <p>
              Create your account to explore ingredient insights, nutrition
              comparisons, and food recommendations in one place.
            </p>
            <div className="auth-features">
              <span>Ingredient insights</span>
              <span>Nutrition comparison</span>
              <span>Personalised profile</span>
            </div>
          </div>
        </section>

        <section className="auth-form-side">
          <div className="auth-card">
            <button type="button" className="auth-brand" onClick={() => onNavigate("home")}>
              LifeLens AI
            </button>
            <p className="auth-kicker">GET STARTED WITH LIFELENS</p>
            <h1>Create account</h1>
            <p className="auth-subtitle">
              Enter your details to create your LifeLens account.
            </p>

            <form onSubmit={submit}>
              <label htmlFor="register-name">Full name</label>
              <input
                id="register-name"
                name="name"
                type="text"
                autoComplete="name"
                placeholder="Your full name"
                value={form.name}
                onChange={update}
                minLength={2}
                maxLength={100}
                required
              />

              <label htmlFor="register-email">Email address</label>
              <input
                id="register-email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                value={form.email}
                onChange={update}
                required
              />

              <label htmlFor="register-password">Password</label>
              <input
                id="register-password"
                name="password"
                type="password"
                autoComplete="new-password"
                placeholder="At least 8 characters"
                value={form.password}
                onChange={update}
                minLength={8}
                maxLength={128}
                required
              />

              <label htmlFor="register-confirm-password">Confirm password</label>
              <input
                id="register-confirm-password"
                name="confirmPassword"
                type="password"
                autoComplete="new-password"
                placeholder="Re-enter your password"
                value={form.confirmPassword}
                onChange={update}
                required
              />

              {error && <div className="auth-error" role="alert">{error}</div>}

              <button className="auth-submit" type="submit" disabled={loading}>
                {loading ? "Creating account..." : "Create account"}
              </button>
            </form>

            <p className="auth-switch">
              Already have an account?{" "}
              <button type="button" onClick={() => onNavigate("login")}>
                Sign in
              </button>
            </p>
            <button type="button" className="auth-back" onClick={() => onNavigate("home")}>
              Continue without signing in
            </button>
          </div>
        </section>
      </div>
    </div>
  );
}
