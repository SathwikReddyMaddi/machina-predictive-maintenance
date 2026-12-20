import React, { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import axios from "axios";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import {
  Fan,
  Activity,
  Boxes,
  Bell,
  Wrench,
  ChartNoAxesCombined,
  LogOut,
  ArrowRight,
  Download,
} from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import "./style.css";
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  withCredentials: true,
  xsrfCookieName: "csrf_access_token",
  xsrfHeaderName: "X-CSRF-TOKEN",
});
let refreshing;
api.interceptors.response.use(undefined, async (error) => {
  const req = error.config;
  if (
    error.response?.status !== 401 ||
    !req ||
    req.retried ||
    req.url === "refresh" ||
    req.url.startsWith("auth/") ||
    !document.cookie
      .split("; ")
      .some((c) => c.startsWith("csrf_refresh_token="))
  )
    throw error;
  req.retried = true;
  refreshing ??= api
    .post("refresh", null, { xsrfCookieName: "csrf_refresh_token" })
    .finally(() => {
      refreshing = undefined;
    });
  await refreshing;
  return api.request(req);
});
const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
const get = async (path) => (await api.get(path)).data;
const pct = (n) => (100 * n).toFixed(1) + "%";
const logo = (
  <strong>
    <Fan size={30} />
    Machina
  </strong>
);
const pages = ["Overview", "Equipment", "Alerts", "Maintenance", "Models"];
const icons = [Activity, Boxes, Bell, Wrench, ChartNoAxesCombined];
function download(rows) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([rows.map((r) => r.join(",")).join("\n")], { type: "text/csv" }),
  );
  a.download = "machina.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
function Login({ act }) {
  const [mode, set] = state("");
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(
      z.object({
        email: z.string().email(),
        password: z.string().min(10).max(128),
      }),
    ),
  });
  return (
    <main>
      <header>
        {logo}
        <button onClick={() => set("login")}>Sign in</button>
      </header>
      <section>
        <div>
          <small>01 / INDUSTRIAL INTELLIGENCE</small>
          <h1>
            Predict failures.
            <br />
            <em>Prevent downtime.</em>
          </h1>
          <p>
            Track turbofan degradation, investigate risk and plan maintenance
            with NASA C-MAPSS engine simulations.
          </p>
          <button onClick={() => act("auth/demo", {}, "/Overview")}>
            Explore demo <ArrowRight />
          </button>{" "}
          <button className="light" onClick={() => set("register")}>
            Create account
          </button>
        </div>
        {mode ? (
          <form
            onSubmit={handleSubmit((d) => act("auth/" + mode, d, "/Overview"))}
          >
            <h2>{mode === "login" ? "Sign in" : "Create account"}</h2>
            <input placeholder="Email" {...register("email")} />
            <input
              type="password"
              placeholder="Password · 10–128 characters"
              {...register("password")}
            />
            {Object.keys(errors).length > 0 && (
              <p>Check your email and password length.</p>
            )}
            <button>Continue</button>
          </form>
        ) : (
          <div className="rotor">
            <svg viewBox="-200 -200 400 400">
              {Array.from({ length: 32 }, (_, i) => (
                <path
                  key={i}
                  transform={"rotate(" + i * 11.25 + ")"}
                  fill="currentColor"
                  d="M0 32 Q100 70 67 179 L40 186 Q85 80 -6 35Z"
                />
              ))}
              <circle r="28" fill="none" stroke="currentColor" />
            </svg>
          </div>
        )}
      </section>
    </main>
  );
}
function Plot({ data, field }) {
  return (
    <ResponsiveContainer width="100%" height={230}>
      <AreaChart data={data}>
        <CartesianGrid vertical={false} stroke="#e4e7e6" />
        <XAxis dataKey="cycle" minTickGap={36} />
        <YAxis width={55} domain={["auto", "auto"]} />
        <Tooltip />
        <Area
          dataKey={field}
          stroke="#287f79"
          fill="#d4eae5"
          strokeWidth={2}
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
function Models() {
  const { data: m } = useQuery({
    queryKey: ["metrics"],
    queryFn: () => get("metrics"),
  });
  if (!m) return "Loading metrics…";
  return (
    <article>
      <small>FD001 / 100 TEST ENGINES</small>
      <h2>Model comparison</h2>
      {Object.entries(m)
        .filter(([, v]) => v.classes || v.rmse)
        .map(([k, v]) => (
          <div className="row" key={k}>
            {k}
            <b>
              {v.rmse
                ? "RMSE " + v.rmse.toFixed(2)
                : "Accuracy " + pct(v.accuracy)}
            </b>
          </div>
        ))}
      <h3>GRU loss · training</h3>
      <Plot
        data={m.GRU.loss.map(([loss], cycle) => ({ cycle, loss }))}
        field="loss"
      />
    </article>
  );
}
function Detail({ a, edit, act }) {
  const [field, set] = state("rul"),
    [live, play] = state(false),
    [cursor, seek] = state(1);
  const path = "assets/" + a.id;
  const { data: rows = [] } = useQuery({
    queryKey: [path],
    queryFn: () => get(path),
  });
  useEffect(() => {
    if (live) {
      const id = setInterval(
        () => seek((i) => Math.min(i + 1, rows.length)),
        500,
      );
      return () => clearInterval(id);
    }
  }, [live, rows.length]);
  const shown = live ? rows.slice(0, cursor) : rows,
    r = shown.at(-1);
  return (
    <>
      <h2>{a.name}</h2>
      {r && (
        <>
          <div className="cards">
            {[
              ["Remaining cycles", r.rul.toFixed(1)],
              ["30-cycle failure risk", pct(r.risk)],
              ["RUL status", r.status],
              ["Classifier", r.state],
            ].map(([k, v]) => (
              <article key={k}>
                <small>{k}</small>
                <h2>{v}</h2>
              </article>
            ))}
          </div>
          <article>
            <header>
              <select value={field} onChange={(e) => set(e.target.value)}>
                {[
                  "rul",
                  "risk",
                  "anomaly",
                  ...Array.from({ length: 21 }, (_, i) => "S" + (i + 1)),
                ].map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
              <button
                onClick={() => {
                  seek(1);
                  play(!live);
                }}
              >
                {live ? "End replay" : "Replay cycles"}
              </button>
              <button
                aria-label="Download report"
                onClick={() =>
                  download([
                    ["cycle", "rul", "risk", "status", "state", "anomaly"],
                    ...rows.map((x) => [
                      x.cycle,
                      x.rul,
                      x.risk,
                      x.status,
                      x.state,
                      x.anomaly,
                    ]),
                  ])
                }
              >
                <Download />
              </button>
            </header>
            <Plot
              field={field}
              data={shown.map((x) => ({
                ...x,
                [field]: field.startsWith("S")
                  ? x.raw[4 + Number(field.slice(1))]
                  : x[field],
              }))}
            />
            <p>
              {r.version} · Cycle {r.cycle} ·{" "}
              {r.failure ? "Failure likely" : "Below failure threshold"} ·{" "}
              {r.anomaly > 0 ? "Anomalous" : "Normal"} · {r.time}
            </p>
            <p>
              Healthy / Warning / Critical ·{" "}
              {r.probabilities.map(pct).join(" / ")}
            </p>
            <h3>Sensor associations</h3>
            {Object.entries(r.effects).map(([k, v]) => (
              <div key={k} className="row">
                Sensor {k}
                <b>
                  {v > 0 ? "+" : ""}
                  {pct(v)}
                </b>
              </div>
            ))}
            <p>
              Risk change against median feature values. Associations do not
              prove cause.{" "}
              {r.failure || r.status !== "Healthy"
                ? "Consider an engineering review before the next cycle."
                : "Continue monitoring."}{" "}
              Decision support only.
            </p>
          </article>
        </>
      )}
      {edit && (
        <article>
          <h3>Prediction laboratory · next cycle {(a.cycle || 0) + 1}</h3>
          <p>
            One FD001 unit, sequential cycles beginning at 1. Enter unit, cycle,
            three settings and 21 sensors. CSV accepts up to 500 rows without
            headers.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              act(path, e.target.row.value, undefined, true);
            }}
          >
            <textarea
              name="row"
              required
              placeholder="Comma-separated readings"
            />
            <button>Run prediction</button>
          </form>
          <label>
            Batch CSV{" "}
            <input
              type="file"
              accept=".csv"
              onChange={async (e) => {
                if (e.target.files[0])
                  act(path, await e.target.files[0].text(), undefined, true);
              }}
            />
          </label>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              act(
                "orders/" + a.id,
                { title: e.target.task.value },
                "/Maintenance",
              );
            }}
          >
            <input
              name="task"
              required
              placeholder="Describe maintenance task"
            />
            <button>Create work order</button>
          </form>
        </article>
      )}
    </>
  );
}
function App() {
  const nav = useNavigate(),
    [, page, id] = useLocation().pathname.split("/");
  const [error, err] = state("");
  const {
    data: d,
    isLoading,
    isError,
  } = useQuery({
    queryKey: ["fleet"],
    queryFn: () => get("fleet"),
    refetchInterval: 15000,
  });
  async function act(path, data, to, csv) {
    err("");
    try {
      const res = await api.post(
        path,
        data,
        csv ? { headers: { "Content-Type": "text/csv" } } : {},
      );
      if (path === "logout" || path.startsWith("auth")) qc.clear();
      await qc.invalidateQueries();
      if (to || path === "assets") nav(to || "/Equipment/" + res.data.id);
    } catch (e) {
      err(
        "Request failed (" +
          (e.response?.status || "network") +
          "). Check credentials, permissions or cycle format.",
      );
    }
  }
  if (isLoading) return <p>Connecting to Machina…</p>;
  const active = pages.includes(page) ? page : "Overview",
    a = d?.items.find((x) => x.id === Number(id)),
    edit = d?.role !== "viewer";
  return (
    <>
      {error && (
        <button className="error" onClick={() => err("")}>
          {error} ×
        </button>
      )}
      {isError || !d ? (
        <Login act={act} />
      ) : (
        <div className="shell">
          <aside>
            {logo}
            {pages.map((p, i) => {
              const Icon = icons[i];
              return (
                <Link
                  key={p}
                  className={active === p ? "active" : ""}
                  to={"/" + p}
                >
                  <Icon />
                  {p}
                </Link>
              );
            })}
            <button onClick={() => act("logout", {}, "/")}>
              <LogOut />
              Sign out
            </button>
          </aside>
          <main>
            <small>
              {" "}
              MACHINA /{" "}
              {d.role === "viewer"
                ? "READ-ONLY DEMO · NASA SIMULATION"
                : d.email}
            </small>
            <h1>{active}</h1>
            {active === "Models" ? (
              <Models />
            ) : a ? (
              <Detail key={id} {...{ a, edit, act }} />
            ) : ["Overview", "Equipment"].includes(active) ? (
              <>
                {active === "Overview" && (
                  <div className="cards">
                    {["Fleet", "Healthy", "Warning", "Critical"].map((s) => (
                      <article key={s}>
                        <small>{s}</small>
                        <h2 className={s}>
                          {
                            d.items.filter(
                              (x) => s === "Fleet" || x.status === s,
                            ).length
                          }
                        </h2>
                      </article>
                    ))}
                  </div>
                )}
                <article>
                  <h2>Engine inventory</h2>
                  {edit && (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        act("assets", { name: e.target.name.value });
                      }}
                    >
                      <input
                        name="name"
                        placeholder="Equipment name"
                        required
                      />
                      <button>Register engine</button>
                    </form>
                  )}
                  {d.items.map((x) => (
                    <Link key={x.id} className="row" to={"/Equipment/" + x.id}>
                      <b>{x.name}</b>
                      {x.status && (
                        <>
                          <span className={x.status}>{x.status}</span>
                          <span>{x.rul.toFixed(1)} cycles left</span>
                          <span>{pct(x.risk)} risk</span>
                        </>
                      )}
                      <ArrowRight />
                    </Link>
                  ))}
                </article>
              </>
            ) : (
              <article>
                {d.events
                  .filter(
                    (x) =>
                      x.kind === (active === "Alerts" ? "Alert" : "Work order"),
                  )
                  .map((x) => (
                    <div className="row" key={x.id}>
                      <Link to={"/Equipment/" + x.asset}>{x.name}</Link>
                      {x.title} · {x.status}
                      {edit && x.status !== "Closed" && (
                        <button onClick={() => act("events/" + x.id)}>
                          {x.status !== "Open"
                            ? "Close"
                            : active === "Alerts"
                              ? "Acknowledge"
                              : "Start"}
                        </button>
                      )}
                    </div>
                  ))}
                <p>End of records</p>
              </article>
            )}
          </main>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <QueryClientProvider client={qc}>
      <App />
    </QueryClientProvider>
  </BrowserRouter>,
);
