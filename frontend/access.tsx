import { useEffect, useState, type ReactNode, type FormEvent } from "react";
import {
  Sprout,
  Users,
  ArrowRight,
  ArrowLeft,
  Eye,
  EyeOff,
  Mail,
  LockKeyhole,
} from "lucide-react";
import { connect, enter, type Account, type Mode } from "./session";
import "./access.css";

export function Access({
  children,
}: {
  children: (account?: Account) => ReactNode;
}) {
  const [workspace, open] = useState<
    Account | "desktop" | "waiting" | "failed" | undefined
  >("waiting");
  const [mode, setMode] = useState<Mode>("login");
  const [visible, reveal] = useState(false);
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  useEffect(() => {
    connect()
      .then(open)
      .catch(() => open("failed"));
  }, []);
  if (workspace === "desktop") return children();
  if (typeof workspace === "object") return children(workspace);
  const demo = mode === "demo",
    signup = mode === "signup";
  function change(next: Mode) {
    fail("");
    reveal(false);
    setMode(next);
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const password = String(data.get("password"));
    if (signup && password !== data.get("confirm"))
      return fail("The passwords don’t match.");
    wait(true);
    fail("");
    try {
      const account = await enter(mode, String(data.get("email")), password);
      window.scrollTo(0, 0);
      open(account);
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unable to sign in. Please retry.");
    } finally {
      wait(false);
    }
  }
  return (
    <div className="account-screen">
      <section className="glass gateway" aria-label="Farm workspace">
        <div className="brand">
          <Sprout />
          FasalRakshak
        </div>
        {workspace === "waiting" ? (
          <p role="status">Opening your workspace…</p>
        ) : workspace === "failed" ? (
          <>
            <p role="alert">Couldn’t connect to your workspace.</p>
            <button onClick={() => location.reload()}>Try again</button>
          </>
        ) : (
          <>
            <h1>
              {demo
                ? "Shared demo"
                : signup
                  ? "Create an account"
                  : "Welcome back"}
            </h1>
            <p>
              {demo
                ? "Anyone with the demo password can view and edit these farms. Use example data only."
                : signup
                  ? "Start with a private workspace for your farms."
                  : "Sign in to manage your farms and crop cycles."}
            </p>
            <form key={mode} onSubmit={submit}>
              {!demo && (
                <label>
                  Email address
                  <span>
                    <Mail />
                    <input
                      name="email"
                      type="email"
                      required
                      maxLength={254}
                      autoComplete="username"
                      placeholder="you@example.com"
                    />
                  </span>
                </label>
              )}
              <label>
                {demo ? "Demo password" : "Password"}
                <span>
                  <LockKeyhole />
                  <input
                    name="password"
                    required
                    minLength={signup ? 8 : 1}
                    type={visible ? "text" : "password"}
                    autoComplete={signup ? "new-password" : "current-password"}
                    placeholder={
                      signup ? "At least 8 characters" : "Enter password"
                    }
                  />
                  <button
                    type="button"
                    className="link"
                    aria-label={visible ? "Hide password" : "Show password"}
                    onClick={() => reveal(!visible)}
                  >
                    {visible ? <EyeOff /> : <Eye />}
                  </button>
                </span>
              </label>
              {signup && (
                <label>
                  Confirm password
                  <span>
                    <LockKeyhole />
                    <input
                      name="confirm"
                      type={visible ? "text" : "password"}
                      required
                      autoComplete="new-password"
                      placeholder="Repeat password"
                    />
                  </span>
                </label>
              )}
              {error && <div role="alert">{error}</div>}
              <button disabled={busy}>
                {busy
                  ? "Please wait…"
                  : demo
                    ? "Open demo"
                    : signup
                      ? "Create account"
                      : "Sign in"}
                <ArrowRight />
              </button>
            </form>
            <div className="access-change">
              {demo
                ? null
                : signup
                  ? "Already have an account?"
                  : "New to FasalRakshak?"}
              <button
                className="link"
                disabled={busy}
                onClick={() => change(mode === "login" ? "signup" : "login")}
              >
                {demo ? (
                  <>
                    <ArrowLeft size={16} />
                    Back to sign in
                  </>
                ) : signup ? (
                  "Sign in"
                ) : (
                  "Sign up"
                )}
              </button>
            </div>
            {mode === "login" && (
              <div className="access-demo">
                <button
                  className="link"
                  disabled={busy}
                  onClick={() => change("demo")}
                >
                  <Users size={17} />
                  Open shared demo
                </button>
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
}
