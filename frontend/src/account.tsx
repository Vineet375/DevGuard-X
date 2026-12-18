import { useState, useEffect } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { type SupabaseClient } from "@supabase/supabase-js";
import { ShieldCheck, UserRound, KeyRound, MailCheck } from "lucide-react";
import { api, bindSession, type Health, useData } from "./data";

const site = "https://devguard-x.vercel.app";
const project = "https://jlqgrflhkamrfgcocjpw.supabase.co";
const storageKey = "dgx-account-v1";
const path = location.pathname;
let code = ["/verify", "/reset"].includes(path)
  ? new URLSearchParams(location.search).get("code")
  : null;
if (["/verify", "/reset"].includes(path) && (location.search || location.hash))
  history.replaceState(null, "", path);
type Member = {
  uid: string;
  name: string;
  admin: boolean;
  approved: boolean;
  repositories: string[];
};
type Client = SupabaseClient;
let client: Client | undefined;
let initialized: Promise<Client> | undefined;
async function connect() {
  const config = await api<{ url: string; key: string }>("/auth/config");
  if (config.url !== project || !/^sb_publishable_[\w-]+$/.test(config.key))
    throw Error();
  const { createClient } = await import("@supabase/supabase-js");
  // Share only the PKCE verifier across email tabs. Keep sessions tab-local.
  const store = (key: string) =>
    key === storageKey + "-code-verifier" ? localStorage : sessionStorage;
  client = createClient(project, config.key, {
    auth: {
      flowType: "pkce",
      storage: {
        getItem: (key: string) => store(key).getItem(key),
        setItem: (key: string, value: string) => store(key).setItem(key, value),
        removeItem: (key: string) => store(key).removeItem(key),
      },
      storageKey,
      detectSessionInUrl: false,
      autoRefreshToken: true,
      persistSession: true,
    },
  });
  return client;
}
async function logout() {
  bindSession("");
  try {
    const result = await client?.auth.signOut({ scope: "local" });
    if (result?.error) throw result.error;
  } catch {
    sessionStorage.setItem("dgx-logout-warning", "1");
  } finally {
    sessionStorage.removeItem(storageKey);
    localStorage.removeItem(storageKey + "-code-verifier");
    location.replace("/");
  }
}
export function useAccount(health?: Health) {
  const [user, setUser] = useState<Member>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const [tick, setTick] = useState(0);
  const enabled = !!health?.accounts;
  const reload = () => setTick((v) => v + 1);
  const go = useNavigate();
  const accountRoute = [
    "/login",
    "/register",
    "/forgot",
    "/verify",
    "/reset",
  ].includes(useLocation().pathname);
  useEffect(() => {
    if (!health || health.mode !== "demo") return;
    let live = true,
      dispose = () => {};
    const expired = () => {
      if (live) {
        bindSession("");
        setUser(undefined);
        setError("Session expired or revoked. Sign out and sign in again.");
        setBusy(false);
      }
    };
    window.addEventListener("account-expired", expired);
    async function boot() {
      if (
        !enabled ||
        (!sessionStorage.getItem(storageKey) &&
          !code &&
          !["/login", "/register", "/forgot", "/verify", "/reset"].includes(
            location.pathname,
          ))
      )
        return;
      try {
        const sdk = await (initialized ??= connect());
        if (!live) return;
        if (code) {
          const received = code;
          code = null;
          const { error } = await sdk.auth.exchangeCodeForSession(received);
          if (error)
            throw Error(
              "This link is invalid or expired. Request another in the same browser.",
            );
        }
        const { data, error } = await sdk.auth.getSession();
        if (!live) return;
        if (error) throw Error("Please sign in again.");
        if (!data.session) {
          setUser(undefined);
          bindSession("");
          return;
        }
        const uid = data.session.user.id;
        bindSession(data.session.access_token);
        const listener = sdk.auth.onAuthStateChange((event, s) => {
          if (!live) return;
          if (!s || s.user.id !== uid) {
            expired();
            return;
          }
          if (event === "TOKEN_REFRESHED") bindSession(s.access_token);
        });
        dispose = () => listener.data.subscription.unsubscribe();
        const record = await api<Member>("/account");
        if (!live) return;
        if (record.uid !== uid) throw Error("Session changed. Sign in again.");
        setUser(record);
        if (
          ["/login", "/verify", "/register", "/forgot"].includes(
            location.pathname,
          )
        )
          go("/", { replace: true });
      } catch (e) {
        if (live) {
          if (!client) initialized = undefined;
          setError(
            (e as Error).message ||
              "Account service unavailable. Retry shortly.",
          );
        }
      }
    }
    setError("");
    void boot().finally(() => {
      if (live) setBusy(false);
    });
    return () => {
      live = false;
      dispose();
      window.removeEventListener("account-expired", expired);
    };
  }, [health?.mode, enabled, tick, accountRoute]);
  return { user, error, busy, reload, enabled };
}
type State = ReturnType<typeof useAccount>;
export function AccountMenu({ session: s }: { session: State }) {
  const { pathname } = useLocation();
  if (s.busy) return null;
  if (s.error) return <button onClick={logout}>Sign out</button>;
  if (s.user)
    return (
      <div className="panel identity">
        <UserRound size={18} />
        <Link to="/account">{s.user.name || "My profile"}</Link>
        <span>{s.user.admin ? "Administrator" : "Developer"}</span>
        {s.user.admin && <Link to="/admin">Access management</Link>}
        <button onClick={logout}>Sign out</button>
      </div>
    );
  if (
    ["/login", "/register", "/verify", "/reset", "/forgot"].includes(pathname)
  )
    return <Link to="/">← Back to public demo</Link>;
  return (
    <div className="panel identity">
      <div>
        <strong>Public demo</strong>
        <p>Synthetic examples only. History stays in this browser session.</p>
      </div>
      {s.enabled && (
        <>
          <Link className="button" to="/login">
            Sign in
          </Link>
          <Link className="button" to="/register">
            Create account
          </Link>
        </>
      )}
      {sessionStorage.getItem("dgx-logout-warning") && (
        <p role="alert">
          Local session cleared. Server sign-out could not be confirmed.
        </p>
      )}
    </div>
  );
}
const titles: Record<string, string> = {
  "/login": "Sign in",
  "/register": "Create account",
  "/verify": "Verify your email",
  "/forgot": "Reset your password",
  "/reset": "Choose a new password",
};
export function AccountPage({ session: s }: { session: State }) {
  const p = useLocation().pathname;
  const go = useNavigate();
  const [msg, notice] = useState("");
  const [error, problem] = useState("");
  const [sending, setSending] = useState(false);
  const user = s.user;
  if (s.busy) return <p role="status">Checking your session…</p>;
  if (s.error)
    return (
      <div className="panel access">
        <p role="alert">{s.error}</p>
        <button onClick={s.reload}>Retry</button>
      </div>
    );
  if (!s.enabled)
    return (
      <p>
        Account access is unavailable. <Link to="/">Open public demo</Link>
      </p>
    );
  if (p === "/admin" && user?.admin)
    return <Administration refresh={s.reload} />;
  if (!user && !titles[p])
    return (
      <Link className="button" to="/login">
        Sign in to continue
      </Link>
    );
  const account = !!user && p !== "/reset";
  const reset = p === "/reset";
  const verify = p === "/verify";
  const register = p === "/register";
  const forgot = p === "/forgot";
  const title = account ? "My account" : titles[p];
  const Icon = account
    ? UserRound
    : verify
      ? MailCheck
      : reset || forgot
        ? KeyRound
        : ShieldCheck;
  async function submit(form: HTMLFormElement) {
    setSending(true);
    notice("");
    problem("");
    const data = new FormData(form);
    const value = (name: string) => String(data.get(name) || "");
    const email = value("email").trim(),
      password = value("password");
    try {
      if (account) {
        await api("/account", "POST", { name: value("name") });
        notice("Profile saved.");
        s.reload();
        return;
      }
      const sdk = await (initialized ??= connect());
      const auth = sdk.auth;
      if (reset && user) {
        if (password !== value("confirm")) throw Error("Passwords must match.");
        const { error } = await auth.updateUser({ password });
        if (error)
          throw Error(
            "Unable to update password. Try a different password or request a new link.",
          );
        await logout();
        return;
      }
      if (forgot) {
        const { error } = await auth.resetPasswordForEmail(email, {
          redirectTo: site + "/reset",
        });
        if (error)
          throw Error(
            "Recovery request failed. Check delivery settings or try again later.",
          );
        notice(
          "If the account exists, check your inbox for recovery instructions.",
        );
        return;
      }
      if (verify || reset) {
        const { data, error } = await auth.verifyOtp({
          email,
          token: value("otp"),
          type: reset ? "recovery" : "email",
        });
        if (error || !data.session)
          throw Error("Invalid or expired code. Request a new email.");
        if (reset) {
          form.reset();
          s.reload();
          return;
        }
      } else if (register) {
        const { data, error } = await auth.signUp({
          email,
          password,
          options: { emailRedirectTo: site + "/verify" },
        });
        if (error)
          throw Error(
            "Could not register. Check your email and password or try again later.",
          );
        if (!data.session) {
          go("/verify");
          return;
        }
      } else {
        const { error } = await auth.signInWithPassword({ email, password });
        if (error)
          throw Error(
            error.status === 429
              ? "Too many attempts. Try again later."
              : "Check your credentials and confirm your email before signing in.",
          );
      }
      location.replace("/");
    } catch (e) {
      problem((e as Error).message);
    } finally {
      setSending(false);
    }
  }
  return (
    <section className="panel access">
      <Icon size={30} color="var(--blue)" />
      <h1>{title}</h1>
      {account ? (
        <>
          <p>
            {user.name || "Developer"} ·{" "}
            {user.admin ? "Administrator" : "Developer"}
          </p>
          <code>{user.uid}</code>
          {!user.approved ? (
            <div className="pending">
              <strong>Pending approval</strong>
              <p>
                An administrator must approve repository scans. Share your
                account ID with your administrator.
              </p>
              <button onClick={s.reload}>Check access</button>
            </div>
          ) : (
            <Link to="/repositories">Open repositories →</Link>
          )}
        </>
      ) : (
        <p>
          {verify
            ? "Follow the verification link or enter a code if your email contains one."
            : forgot
              ? "Enter the address you used to register."
              : register
                ? "Create a private workspace. Repository scans require approval."
                : reset
                  ? user
                    ? "Use at least 12 characters. Saving signs you out."
                    : "Open the recovery link or enter your email recovery code."
                  : "Access your repositories, reports and scan history."}
        </p>
      )}
      <form
        key={user?.uid ?? "guest"}
        onSubmit={(e) => {
          e.preventDefault();
          void submit(e.currentTarget);
        }}
      >
        {account ? (
          <label>
            Display name
            <input
              required
              name="name"
              maxLength={60}
              defaultValue={user.name}
            />
          </label>
        ) : (
          <>
            {!(reset && user) && (
              <label>
                Email address
                <input
                  name="email"
                  autoComplete="email"
                  type="email"
                  required
                  maxLength={254}
                />
              </label>
            )}
            {verify || (reset && !user) ? (
              <label>
                Email code
                <input
                  required
                  name="otp"
                  autoComplete="one-time-code"
                  inputMode="numeric"
                  pattern="[0-9]{6,10}"
                />
              </label>
            ) : (
              !forgot && (
                <>
                  <label>
                    Password
                    <input
                      required
                      type="password"
                      name="password"
                      minLength={register || reset ? 12 : 1}
                      maxLength={128}
                      autoComplete={
                        register || reset ? "new-password" : "current-password"
                      }
                    />
                  </label>
                  {register && <small>At least 12 characters</small>}
                  {reset && (
                    <label>
                      Confirm password
                      <input
                        type="password"
                        required
                        name="confirm"
                        autoComplete="new-password"
                      />
                    </label>
                  )}
                </>
              )
            )}
          </>
        )}
        {error && (
          <p role="alert" className="problem">
            {error}
          </p>
        )}
        {msg && <p role="status">{msg}</p>}
        <button disabled={sending} className="primary">
          {sending
            ? "Please wait…"
            : account
              ? "Save profile"
              : forgot
                ? "Send recovery email"
                : verify || (reset && !user)
                  ? "Verify code"
                  : reset
                    ? "Update password"
                    : title}
        </button>
      </form>
      {!account && (
        <div className="accountLinks">
          {p === "/login" ? (
            <>
              <Link to="/forgot">Forgot password?</Link>
              <Link to="/register">Create account</Link>
            </>
          ) : (
            <Link to="/login">Sign in</Link>
          )}
          {forgot && <Link to="/reset">Enter recovery code</Link>}
          {p === "/login" && <Link to="/verify">Verify email</Link>}
        </div>
      )}
    </section>
  );
}

function Administration({ refresh }: { refresh: () => void }) {
  const data = useData<{
    users: (Member & { scans: number })[];
    repositories: string[];
    states: Record<string, number>;
  }>("/admin");
  const [error, setError] = useState("");
  const [busy, wait] = useState(false);
  async function post(path: string, body: unknown) {
    setError("");
    wait(true);
    try {
      await api("/admin/" + path, "POST", body);
      data.retry();
      refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      wait(false);
    }
  }
  if (!data.data) return <p>{data.error || "Loading access policy…"}</p>;
  return (
    <section className="management">
      <h1>Access management</h1>
      <p>
        Scan activity ·{" "}
        {Object.entries(data.data.states)
          .map(([s, n]) => s + " " + n)
          .join(" · ") || "No scans"}
      </p>
      {error && <p role="alert">{error}</p>}
      <h2>Accounts</h2>
      {data.data.users.map((u) => (
        <div className="panel identity" key={u.uid}>
          <div>
            <strong>
              {u.name || "Unnamed account"} ·{" "}
              {u.admin ? "Administrator" : "Developer"}
            </strong>
            <p>
              {u.uid} · {u.scans} scans
            </p>
          </div>
          <button
            disabled={busy}
            onClick={() =>
              post("accounts/" + u.uid, {
                approved: !u.approved,
                admin: u.admin,
              })
            }
          >
            {u.approved ? "Revoke scans" : "Approve scans"}
          </button>
          <button
            disabled={busy}
            onClick={() => {
              if (confirm("Change administrator access for " + u.uid + "?"))
                void post("accounts/" + u.uid, {
                  approved: u.approved,
                  admin: !u.admin,
                });
            }}
          >
            {u.admin ? "Remove admin" : "Make admin"}
          </button>
        </div>
      ))}
      <h2>Approved repositories</h2>
      <form
        className="identity"
        onSubmit={(e) => {
          e.preventDefault();
          void post("policy", {
            slug: new FormData(e.currentTarget).get("slug"),
            enabled: true,
          });
        }}
      >
        <input
          required
          name="slug"
          aria-label="Repository slug"
          placeholder="owner/repository"
        />
        <button disabled={busy}>Approve repository</button>
      </form>
      {data.data.repositories.map((slug) => (
        <div className="panel identity" key={slug}>
          <strong>{slug}</strong>
          <button
            disabled={busy}
            onClick={() => post("policy", { slug, enabled: false })}
          >
            Revoke
          </button>
        </div>
      ))}
    </section>
  );
}
