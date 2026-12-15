import type { AuthClient } from "@supabase/auth-js";

export type Account = { id: string; label: string };
const demoKey = "fasal-demo";
const demo = { id: "demo", label: "Shared demo" };
let client: InstanceType<typeof AuthClient> | undefined;
let active: Account | undefined;

export async function connect(): Promise<Account | "desktop" | undefined> {
  const response = await fetch("/api/access", { cache: "no-store" });
  if (!response.ok) throw Error("Cannot reach the workspace.");
  const config = await response.json();
  if (config.hosted === false) return "desktop";
  const { AuthClient } = await import("@supabase/auth-js");
  const key = (sessionStorage.fasalKey ||= "fasal-" + crypto.randomUUID());
  client = new AuthClient({
    url: config.url,
    headers: { apikey: config.key },
    storage: sessionStorage,
    storageKey: key,
    detectSessionInUrl: false,
  });
  const { data, error } = await client.getSession();
  if (error) throw error;
  const user = data.session?.user;
  active = user
    ? { id: user.id, label: user.email! }
    : sessionStorage.getItem(demoKey)
      ? demo
      : undefined;
  client.onAuthStateChange((event, session) => {
    if (
      active &&
      active !== demo &&
      (event === "SIGNED_OUT" || active.id !== session?.user.id)
    )
      clearSession();
  });
  return active;
}

export type Mode = "login" | "signup" | "demo";

export async function enter(mode: Mode, email: string, password: string) {
  if (mode === "demo") {
    const res = await fetch("/api/demo/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password }),
    });
    if (!res.ok)
      throw Error(
        res.status === 401
          ? "Incorrect demo password."
          : "Demo unavailable. Try again.",
      );
    sessionStorage.setItem(demoKey, (await res.json()).token);
    active = demo;
  } else {
    const credentials = { email: email.trim(), password };
    const { data, error } =
      mode === "signup"
        ? await client!.signUp(credentials)
        : await client!.signInWithPassword(credentials);
    if (error) throw Error(error.message);
    if (!data.session)
      throw Error("Check your email to confirm your account, then sign in.");
    active = { id: data.session.user.id, label: data.session.user.email! };
  }
  return active;
}

export async function authorization(): Promise<Record<string, string>> {
  if (!client) return {};
  if (active === demo)
    return { Authorization: "Demo " + sessionStorage.getItem(demoKey) };
  const { data, error } = await client.getSession();
  if (error || !data.session || data.session.user.id !== active?.id) {
    throw Error("Session unavailable. Sign in again.");
  }
  return { Authorization: "Bearer " + data.session.access_token };
}

export function clearSession() {
  sessionStorage.removeItem(demoKey);
  sessionStorage.removeItem(sessionStorage.fasalKey);
  sessionStorage.removeItem("fasalKey");
  sessionStorage.removeItem("farm");
  location.reload();
}

export async function signOut() {
  try {
    if (active === demo) {
      await fetch("/api/demo/logout", {
        method: "POST",
        headers: await authorization(),
      });
    } else {
      await client?.signOut({ scope: "local" });
    }
  } finally {
    clearSession();
  }
}
