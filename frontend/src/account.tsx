import { SyntheticPilot } from "./intelligence";
import type { Proposal } from "./data";
import { useState, useEffect } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { type SupabaseClient } from "@supabase/supabase-js";
import { ShieldCheck, UserRound, KeyRound, MailCheck } from "lucide-react";
import { api, bindSession, type Health, useData } from "./data";

const site = "https://devguard-x.vercel.app";
const project = "https://jlqgrflhkamrfgcocjpw.supabase.co";
const storageKey = "dgx-account-v1";
const path = location.pathname;
const callback = ["/verify", "/reset"].includes(path);
const flowId = callback
  ? new URLSearchParams(location.search).get("sb_flow_id")
  : null;
let invalidLink =
  callback &&
  Boolean(
    location.hash ||
    (location.search && !new URLSearchParams(location.search).get("code")),
  );
const cooldownKey = "dgx-verification-after";
function startCooldown() {
  localStorage.setItem(cooldownKey, String(Date.now() + 60000));
}
function remaining() {
  return Math.max(
    0,
    Math.ceil((Number(localStorage.getItem(cooldownKey)) - Date.now()) / 1000),
  );
}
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
  designated: boolean;
  status: "approved" | "pending" | "revoked" | "suspended";
  email: string;
  verified: boolean;
  public_imports?: boolean;
  repositories: string[];
  requests?: Proposal[];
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
    key.startsWith(storageKey + "-") && key.endsWith("-code-verifier")
      ? localStorage
      : sessionStorage;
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
    for (const key of Object.keys(localStorage))
      if (key.startsWith(storageKey + "-") && key.endsWith("-code-verifier"))
        localStorage.removeItem(key);
    location.replace("/");
  }
}
export function useAccount(health?: Health) {
  const [user, setUser] = useState<Member>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const [tick, setTick] = useState(0);
  const [checked, setChecked] = useState(false);
  const [linkError, setLinkError] = useState(false);
  const enabled = !!health?.accounts;
  const reload = () => {
    setBusy(true);
    setTick((v) => v + 1);
  };
  const checkAccess = () => {
    setChecked(true);
    reload();
  };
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
        if (invalidLink) {
          invalidLink = false;
          code = null;
          setLinkError(true);
        }
        if (code) {
          const received = code;
          code = null;
          const { error } = await sdk.auth.exchangeCodeForSession(
            received,
            flowId === null ? undefined : { flowId },
          );
          if (error) setLinkError(true);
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
        let record = await api<Member>("/account");
        if (!live) return;
        if (record.uid !== uid) throw Error("Session changed. Sign in again.");
        // Display text only. Roles and access always come from the API.
        const name = data.session.user.user_metadata?.display_name;
        if (
          !record.name &&
          record.approved &&
          typeof name === "string" &&
          /^[\p{L}\p{N} ._'-]{1,60}$/u.test(name) &&
          name.trim()
        ) {
          record = await api<Member>("/account", "POST", { name: name.trim() });
          if (!live || record.uid !== uid) return;
        }
        setUser(record);
        if (
          !record.approved &&
          !["/admin", "/reset", "/account"].includes(location.pathname)
        ) {
          go("/account", { replace: true });
          return;
        }
        if (
          ["/login", "/verify", "/register", "/forgot"].includes(
            location.pathname,
          )
        )
          go("/", {
            replace: true,
          });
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
  return {
    user,
    error,
    busy,
    reload,
    enabled,
    checked,
    checkAccess,
    linkError,
  };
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
            Create developer account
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
const statuses = {
  pending: "Pending approval",
  approved: "Approved",
  revoked: "Scan access revoked",
  suspended: "Workspace suspended",
};
function PasswordHint({ value, min }: { value: string; min: number }) {
  const length = Array.from(value).length;
  const score = !length
    ? 0
    : length < min || new Set(value).size < 4
      ? 1
      : length < 12
        ? 2
        : length < 16
          ? 3
          : 4;
  return (
    <div className="strength">
      <meter
        aria-label="Password strength"
        max={4}
        low={2}
        high={3}
        optimum={4}
        value={score}
      />
      <small aria-live="polite">
        {["", "Weak · ", "Fair · ", "Good · ", "Strong · "][score]}At least{" "}
        {min} characters. A unique passphrase of 16 or more is best.
      </small>
    </div>
  );
}
function deliveryError(error: { status?: number; code?: string }) {
  if (error.status === 429)
    return "Too many requests. Email delivery is limited. Wait up to an hour before trying again.";
  if (error.code === "weak_password")
    return "Choose a longer, less predictable password.";
  if (error.code === "email_address_not_authorized" || error.status === 500)
    return "Email delivery is restricted. Contact the administrator to check the mail provider.";
  return "Request failed. Check the address and try again later.";
}
export function AccountPage({ session: s }: { session: State }) {
  const { pathname: p, state } = useLocation();
  const go = useNavigate();
  const [msg, notice] = useState("");
  const [error, problem] = useState("");
  const [sending, setSending] = useState(false);
  const [wait, setWait] = useState(remaining);
  const [resending, setResending] = useState(false);
  const [passwordText, setPasswordText] = useState("");
  const min = s.user?.admin ? 12 : 6;
  useEffect(() => {
    if (p !== "/verify") return;
    const timer = setInterval(() => setWait(remaining()), 1000);
    return () => clearInterval(timer);
  }, [p]);
  const user = s.user;
  if (s.busy)
    return (
      <p role="status">
        {s.checked ? "Checking workspace access…" : "Checking your session…"}
      </p>
    );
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
  if (p === "/admin" && user?.admin) return <Administration actor={user} />;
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
  async function submit(form: HTMLFormElement, resend = false) {
    if (sending || (resend && remaining() > 0)) return;
    setResending(resend);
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
        if (user.approved) go("/", { replace: true });
        else notice("Profile saved.");
        s.reload();
        return;
      }
      const sdk = await (initialized ??= connect());
      const auth = sdk.auth;
      if (resend && verify) {
        startCooldown();
        setWait(remaining());
        const { error } = await auth.resend({
          type: "signup",
          email,
          options: { emailRedirectTo: site + "/verify" },
        });
        if (error) throw Error(deliveryError(error));
        notice(
          "Request accepted. Only unconfirmed accounts can receive another confirmation email. Try signing in if you already opened the link.",
        );
        return;
      }
      if ((register || (reset && user)) && Array.from(password).length < min)
        throw Error("Use at least " + min + " characters.");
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
        if (error) throw Error(deliveryError(error));
        notice(
          "If the account exists, check your inbox and spam folder. Open the newest recovery link in this browser.",
        );
        return;
      }
      if (reset) {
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
        const name = value("name").trim();
        if (!/^[\p{L}\p{N} ._'-]{1,60}$/u.test(name))
          throw Error(
            "Use letters, numbers, spaces, dots, hyphens, underscores or apostrophes for your display name.",
          );
        const { data, error } = await auth.signUp({
          email,
          password,
          options: {
            data: { display_name: name },
            emailRedirectTo: site + "/verify",
          },
        });
        if (
          error &&
          error.code !== "user_already_exists" &&
          error.code !== "email_exists"
        )
          throw Error(deliveryError(error));
        if (!data.session) {
          startCooldown();
          go("/verify", { state: { email } });
          return;
        }
      } else {
        const { error } = await auth.signInWithPassword({ email, password });
        if (error?.code === "email_not_confirmed") {
          go("/verify", { state: { email, unconfirmed: true } });
          return;
        }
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
      setResending(false);
    }
  }
  return (
    <section className="panel access">
      <Icon size={30} color="var(--blue)" />
      <h1>{title}</h1>
      {verify && !account && s.linkError && !state?.unconfirmed && (
        <div role="alert" className="problem">
          <p>
            We couldn’t finish signing you in. Your email may already be
            confirmed. A link can be used once and needs the browser profile
            where you registered.
          </p>
          <Link className="button primary" to="/login">
            Sign in with your password
          </Link>
          <p>
            If sign-in says your email is unverified, request a new link.
            Confirmed accounts won’t receive another confirmation email.
          </p>
        </div>
      )}
      {reset && s.linkError && (
        <p role="alert" className="problem">
          This link is invalid, expired or already used. Try signing in if you
          verified your email, or request a fresh link in this browser.
        </p>
      )}
      {account ? (
        <>
          <dl className="facts">
            <dt>Display name</dt>
            <dd>{user.name || "Not set"}</dd>
            <dt>Email</dt>
            <dd>{user.email}</dd>
            <dt>Verification</dt>
            <dd className={user.verified ? "verified" : ""}>
              {user.verified ? "Email verified" : "Verification unavailable"}
            </dd>
            <dt>Role</dt>
            <dd>{user.admin ? "Administrator" : "Developer"}</dd>
            <dt>Approval</dt>
            <dd>
              {statuses[user.status] ??
                (user.approved ? "Approved" : "Pending approval")}
            </dd>
            <dt>Workspace</dt>
            <dd>{user.approved ? "Scanning enabled" : "Scanning disabled"}</dd>
          </dl>
          <div className="pending">
            {user.approved ? (
              <Link to="/repositories">Open repositories →</Link>
            ) : (
              <p>
                Ask an administrator to review your account ID. Email
                verification and repository approval are separate steps.
              </p>
            )}
            <code>{user.uid}</code>
            <button onClick={s.checkAccess}>Check access</button>
            {s.checked && (
              <p role="status">
                Access refreshed.{" "}
                {user.approved
                  ? "Your workspace is ready."
                  : statuses[user.status] + "."}
              </p>
            )}
          </div>
          <Link to="/reset">Change password</Link>
        </>
      ) : (
        <p>
          {verify && s.linkError && !state?.unconfirmed ? null : verify ? (
            <>
              {state?.unconfirmed && <strong>Email not verified. </strong>}Click
              the confirmation link in the newest email. Check your spam folder.
              Open the link in this browser profile to start your workspace. If
              you confirmed on another device or already registered, sign in
              here.
            </>
          ) : forgot ? (
            "Enter the address you used to register."
          ) : register ? (
            "Choose a display name. Open the confirmation link in this same browser profile. New verified developers can scan reviewed public projects immediately."
          ) : reset ? (
            user ? (
              "Saving signs you out. If you need to sign in again, request a recovery link."
            ) : (
              "Open the recovery link in this browser or enter the code from your recovery email."
            )
          ) : (
            "Access your repositories, reports and scan history."
          )}
        </p>
      )}
      {(verify || p === "/register" || p === "/forgot") && (
        <small>
          Delivery is limited to project team addresses while the default email
          service is in use.{" "}
          <Link to="/">Try the public demo without email</Link>. Use a long,
          unique password for your account.
        </small>
      )}
      <form
        key={user?.uid ?? "guest"}
        onSubmit={(e) => {
          e.preventDefault();
          const resend = verify && !account;
          if (resend) {
            const input = e.currentTarget.elements.namedItem(
              "email",
            ) as HTMLInputElement;
            if (!input.reportValidity()) return;
          }
          void submit(e.currentTarget, resend);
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
            {register && (
              <label>
                Display name
                <input
                  name="name"
                  required
                  maxLength={60}
                  autoComplete="nickname"
                />
              </label>
            )}
            {!(reset && user) && (
              <label>
                Email address
                <input
                  name="email"
                  defaultValue={verify ? state?.email : ""}
                  autoComplete="email"
                  type="email"
                  required
                  maxLength={254}
                />
              </label>
            )}
            {reset && !user ? (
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
              !forgot &&
              !verify && (
                <>
                  <label>
                    Password
                    <input
                      required
                      type="password"
                      name="password"
                      minLength={register || reset ? min : 1}
                      onChange={
                        register || reset
                          ? (e) => setPasswordText(e.target.value)
                          : undefined
                      }
                      maxLength={128}
                      autoComplete={
                        register || reset ? "new-password" : "current-password"
                      }
                    />
                  </label>
                  {(register || reset) && (
                    <PasswordHint value={passwordText} min={min} />
                  )}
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
        {(!verify || account) && (
          <button
            disabled={sending || (account && user.status === "suspended")}
            className="primary"
          >
            {sending && !resending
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
        )}
        {verify && !account && (
          <button
            type="submit"
            id="resend"
            formNoValidate
            disabled={sending || wait > 0}
          >
            {resending
              ? "Requesting email…"
              : wait > 0
                ? "Resend available in " + wait + "s"
                : "Resend verification email"}
          </button>
        )}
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
          {(verify || reset) && <Link to="/forgot">Request recovery link</Link>}
          {forgot && <Link to="/reset">Enter recovery code</Link>}
          {p === "/login" && <Link to="/verify">Verify email</Link>}
        </div>
      )}
    </section>
  );
}

function Administration({ actor }: { actor: Member }) {
  const data = useData<{
    users: (Member & { scans: number; automatic?: boolean })[];
    repositories: string[];
    requests?: (Proposal & { uid: string })[];
    audit?: { at: string; action: string }[];
    blocked?: string[];
    public_imports?: boolean;
    states: Record<string, number>;
    pilot?: boolean;
    independent?: {
      enabled: boolean;
      pending: number;
      active: number;
      completed: number;
      failed: number;
      cancelled: number;
      expired: number;
      recent: { at: string; reason: string }[];
    };
  }>("/admin");
  const [error, setError] = useState("");
  const [busy, wait] = useState(false);
  async function post(path: string, body: unknown) {
    setError("");
    wait(true);
    try {
      await api("/admin/" + path, "POST", body);
      data.retry();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      wait(false);
    }
  }
  if (!data.data) return <p>{data.error || "Loading access policy…"}</p>;
  const q = data.data.independent;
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
      {q && (
        <section className="panel prose">
          <h2>Independent queue</h2>
          <p>
            {!q.enabled
              ? "Worker disabled"
              : q.active
                ? "Active worker lease"
                : q.pending
                  ? "Waiting for manual GitHub dispatch"
                  : "Manual dispatch · No active lease"}
          </p>
          <p>
            Pending {q.pending} · Active {q.active} · Completed including
            partial {q.completed} · Failed or interrupted {q.failed} · Expired
            leases {q.expired} · Cancelled {q.cancelled}
          </p>
          {q.recent.map((event) => (
            <p key={event.at}>
              {new Date(event.at).toLocaleString()} · {event.reason}
            </p>
          ))}
          <button onClick={data.retry}>Refresh queue</button>
        </section>
      )}
      <SyntheticPilot enabled={!!data.data.pilot && actor.approved} />
      <details className="panel prose">
        <summary>Repository controls and recent audit events</summary>
        <p>
          Reviewed scans only · 3 imports and 2 scan requests per developer per
          minute. Independent dispatch stays manual.
        </p>
        <p>
          Blocked projects · {data.data.blocked?.join(", ") || "None recorded"}
        </p>
        {data.data.audit?.map((e, i) => (
          <p key={i}>
            {new Date(e.at).toLocaleString()} · {e.action}
          </p>
        ))}
      </details>
      <h2>Accounts</h2>
      {data.data.users.map((u) => (
        <div className="panel identity" key={u.uid}>
          <div>
            <strong>
              {u.name || "Unnamed account"} ·{" "}
              {u.admin ? "Administrator" : "Developer"}
            </strong>
            <p>
              {u.uid} · {u.scans} scans{" "}
              {u.automatic && "· Automatically provisioned"}
            </p>
          </div>
          <span>{statuses[u.status]}</span>
          {u.uid !== actor.uid &&
            !u.designated &&
            (!u.admin || actor.designated) && (
              <>
                <button
                  disabled={busy}
                  onClick={() =>
                    post("accounts/" + u.uid, {
                      approved: !u.approved,
                      admin: u.admin,
                    })
                  }
                >
                  {u.approved
                    ? "Revoke scans"
                    : u.status === "suspended"
                      ? "Restore and approve"
                      : "Approve scans"}
                </button>
                {!u.admin && u.status !== "suspended" && (
                  <button
                    disabled={busy}
                    onClick={() => {
                      if (
                        confirm(
                          "Suspend all workspace access for " + u.uid + "?",
                        )
                      )
                        void post("accounts/" + u.uid, {
                          approved: false,
                          admin: false,
                          suspended: true,
                        });
                    }}
                  >
                    Suspend workspace
                  </button>
                )}
                {actor.designated && u.status !== "suspended" && (
                  <button
                    disabled={busy}
                    onClick={() => {
                      if (
                        confirm(
                          "Change administrator access for " + u.uid + "?",
                        )
                      )
                        void post("accounts/" + u.uid, {
                          approved: u.approved,
                          admin: !u.admin,
                        });
                    }}
                  >
                    {u.admin ? "Remove admin" : "Make admin"}
                  </button>
                )}
              </>
            )}
        </div>
      ))}
      <h2>Repository requests</h2>
      <p>
        Approval enables this repository for all approved developers. Each
        import still requires public GitHub metadata.
      </p>
      {!data.data.requests?.length && <p>No requests pending.</p>}
      {data.data.requests?.map((r) => (
        <div key={r.id} className="repo">
          <div className="grow">
            <a
              href={"https://github.com/" + r.slug}
              target="_blank"
              rel="noreferrer"
            >
              {r.slug}
            </a>
            <p>
              #{r.id} ·{" "}
              {data.data?.users.find((u) => u.uid === r.uid)?.name ||
                "Developer"}{" "}
              · {new Date(r.created).toLocaleString()}
            </p>
          </div>
          <button
            disabled={busy}
            onClick={() => post("requests/" + r.id, { approve: true })}
          >
            Approve repository
          </button>
          <button
            disabled={busy}
            onClick={() => post("requests/" + r.id, { approve: false })}
          >
            Reject request
          </button>
        </div>
      ))}
      <h2>Public repository imports</h2>
      <div className="panel prose">
        <p>
          Open public repository imports ·{" "}
          {data.data.public_imports ? "Enabled" : "Disabled"}
        </p>
        <p>
          Only metadata and file counts are available outside the reviewed list.
          Disabling imports preserves saved records.
        </p>
        {typeof data.data.public_imports === "boolean" && (
          <button
            disabled={busy}
            onClick={() =>
              post("public-imports", { enabled: !data.data?.public_imports })
            }
          >
            {data.data.public_imports ? "Disable" : "Enable"} public imports
          </button>
        )}
        <form
          className="identity"
          onSubmit={(e) => {
            e.preventDefault();
            void post("policy", {
              slug: new FormData(e.currentTarget).get("slug"),
              enabled: false,
            });
          }}
        >
          <input
            required
            name="slug"
            aria-label="Block repository slug"
            placeholder="owner/repository"
          />
          <button disabled={busy}>Block repository</button>
        </form>
      </div>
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
