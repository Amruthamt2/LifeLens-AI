
import { useState } from "react";
import { authRequest } from "../auth/auth";
import "./Auth.css";

export default function Login({ onNavigate, onSuccess }) {
  const [mode, setMode] = useState("login");
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  function update(event) {
    setForm((previous) => ({
      ...previous,
      [event.target.name]: event.target.value,
    }));
  }

  async function submit(event) {
    event.preventDefault();
    setError("");

    if (
      mode === "register" &&
      form.password !== form.confirmPassword
    ) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);

    try {
      if (mode === "login") {
        await authRequest("login", {
          email: form.email,
          password: form.password,
        });
      } else {
        await authRequest("register", {
          name: form.name,
          email: form.email,
          password: form.password,
        });
      }

      onSuccess();
    } catch (err) {
      setError(
        err.message ||
          (mode === "login"
            ? "Unable to sign in. Please try again."
            : "Unable to create your account. Please try again.")
      );
    } finally {
      setLoading(false);
    }
  }

  function changeMode(nextMode) {
    setMode(nextMode);
    setError("");
    setForm({
      name: "",
      email: "",
      password: "",
      confirmPassword: "",
    });
  }

  return (
    <div className="auth-page">
      <div className="auth-shell">

        {/* LEFT FOOD VISUAL */}
        <section className="auth-visual">
          <div className="auth-visual-brand">
            <span className="auth-visual-brand-mark">L</span>
            <div>
              <strong>LifeLens AI</strong>
              <small>SMARTER FOOD CHOICES</small>
            </div>
            <span className="auth-leaf">🌿</span>
          </div>

          <div className="auth-visual-copy">
            <p className="auth-kicker">
              AI-POWERED FOOD ANALYSIS
            </p>

            <h2>
              Know What's
              <br />
              Inside Your
              <br />
              <span>Packaged Food.</span>
            </h2>

            <p className="auth-description">
              Read labels, extract ingredients, compare
              nutrition and discover healthier alternatives
              with AI.
            </p>

            <div className="auth-features">
              <div>
                <span>▣</span>
                <small>Scan Label</small>
              </div>
              <div>
                <span>⚖</span>
                <small>Compare Products</small>
              </div>
              <div>
                <span>♧</span>
                <small>Ingredients</small>
              </div>
              <div>
                <span>♡</span>
                <small>Alternatives</small>
              </div>
            </div>
          </div>
        </section>

        {/* RIGHT AUTHENTICATION CARD */}
        <section className="auth-form-side">
          <div className="auth-card">

            <div className="auth-tabs">
              <button
                type="button"
                className={mode === "login" ? "active" : ""}
                onClick={() => changeMode("login")}
              >
                Sign In
              </button>

              <button
                type="button"
                className={mode === "register" ? "active" : ""}
                onClick={() => changeMode("register")}
              >
                Create Account
              </button>
            </div>

            <div className="auth-heading">
              <h1>
                {mode === "login"
                  ? "Welcome Back"
                  : "Join LifeLens AI"}
                <span> 🌱</span>
              </h1>

              <p>
                {mode === "login"
                  ? "Sign in to continue with LifeLens AI."
                  : "Create an account to make smarter food choices."}
              </p>
            </div>

            <form onSubmit={submit}>

              {mode === "register" && (
                <>
                  <label htmlFor="auth-name">
                    Full name
                  </label>
                  <div className="auth-input-wrap">
                    <span>♙</span>
                    <input
                      id="auth-name"
                      name="name"
                      type="text"
                      autoComplete="name"
                      placeholder="Enter your full name"
                      value={form.name}
                      onChange={update}
                      minLength={2}
                      maxLength={100}
                      required
                    />
                  </div>
                </>
              )}

              <label htmlFor="auth-email">
                Email address
              </label>
              <div className="auth-input-wrap">
                <span>✉</span>
                <input
                  id="auth-email"
                  name="email"
                  type="email"
                  autoComplete="email"
                  placeholder="Enter your email"
                  value={form.email}
                  onChange={update}
                  required
                />
              </div>

              <label htmlFor="auth-password">
                Password
              </label>
              <div className="auth-input-wrap">
                <span>♙</span>
                <input
                  id="auth-password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete={
                    mode === "login"
                      ? "current-password"
                      : "new-password"
                  }
                  placeholder="Enter your password"
                  value={form.password}
                  onChange={update}
                  minLength={mode === "register" ? 8 : undefined}
                  maxLength={128}
                  required
                />
                <button
                  type="button"
                  className="auth-eye"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label="Toggle password visibility"
                >
                  {showPassword ? "Hide" : "Show"}
                </button>
              </div>

              {mode === "register" && (
                <>
                  <label htmlFor="auth-confirm">
                    Confirm password
                  </label>
                  <div className="auth-input-wrap">
                    <span>♙</span>
                    <input
                      id="auth-confirm"
                      name="confirmPassword"
                      type={showConfirm ? "text" : "password"}
                      autoComplete="new-password"
                      placeholder="Re-enter your password"
                      value={form.confirmPassword}
                      onChange={update}
                      required
                    />
                    <button
                      type="button"
                      className="auth-eye"
                      onClick={() => setShowConfirm(!showConfirm)}
                      aria-label="Toggle confirm password visibility"
                    >
                      {showConfirm ? "Hide" : "Show"}
                    </button>
                  </div>
                </>
              )}

              {mode === "login" && (
                <div className="auth-forgot">
                  <span>Secure sign in</span>
                </div>
              )}

              {error && (
                <div className="auth-error" role="alert">
                  {error}
                </div>
              )}

              <button
                className="auth-submit"
                type="submit"
                disabled={loading}
              >
                {loading
                  ? mode === "login"
                    ? "Signing in..."
                    : "Creating account..."
                  : mode === "login"
                    ? "Sign In  →"
                    : "Create Account  →"}
              </button>
            </form>

            <div className="auth-divider">
              <span>OR</span>
            </div>

            <p className="auth-bottom-text">
              {mode === "login"
                ? "New to LifeLens AI?"
                : "Already have an account?"}

              <button
                type="button"
                onClick={() =>
                  changeMode(
                    mode === "login" ? "register" : "login"
                  )
                }
              >
                {mode === "login" ? "Create Account" : "Sign In"}
              </button>
            </p>

            <button
              type="button"
              className="auth-back"
              onClick={() => onNavigate("home")}
            >
              Continue without signing in
            </button>

          </div>
        </section>
      </div>
    </div>
  );
}
