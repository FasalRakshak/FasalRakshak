import { createRoot } from "react-dom/client";
import { useState, useEffect } from "react";
import { api, profile, Fields, values, type Row, type Spec } from "./forms";
import "@fontsource-variable/manrope";
import "./style.css";
import {
  Sprout,
  LayoutDashboard,
  LandPlot,
  CalendarDays,
  CloudSun,
  ShieldCheck,
  Lightbulb,
  ChartNoAxesCombined,
  NotebookText,
  Settings2,
  ArrowRight,
  Menu,
  X,
  Plus,
  MapPin,
  ChevronRight,
  Leaf,
  Download,
} from "lucide-react";
const pages = [
  "Overview",
  "Farms",
  "Plan",
  "Manage",
  "Monitor",
  "Predict",
  "Act",
  "Assess",
  "Reports",
  "Administration",
];
const icons = [
  LayoutDashboard,
  LandPlot,
  Sprout,
  CalendarDays,
  CloudSun,
  ShieldCheck,
  Lightbulb,
  ChartNoAxesCombined,
  NotebookText,
  Settings2,
];
const titles = [
  "Farm overview",
  "Farm profiles",
  "Crop recommendation",
  "Cultivation planner",
  "Weather & observations",
  "Risk assessment",
  "Field advisory",
  "Yield & finances",
  "Cycle reports",
  "Administration",
];
const caption = [
  "",
  "",
  "Compare crops",
  "Plan activities",
  "Track conditions",
  "Review risks",
  "Explore options",
  "Estimate returns",
];
const money = (x: number) =>
  x.toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  });
const day = (s: string) =>
  new Date(s.slice(0, 10) + "T00:00:00").toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
const sample = {
  name: "Sahyadri Farm",
  farmer: "Demo farmer",
  state: "Maharashtra",
  district: "Pune",
  area: 2,
  unit: "ha",
  soil: "Loam",
  irrigation: "Available",
  season: "Kharif",
  lat: 18.52,
  lon: 73.86,
  N: 90,
  P: 42,
  K: 43,
  ph: 6.5,
};
const climate: Spec[] = [
  ["temperature", "Temperature (°C)", "number", -60, 65],
  ["humidity", "Humidity (%)", "number", 0, 100],
  ["rainfall", "Rainfall (mm)", "number"],
];
function App() {
  const [farms, setFarms] = useState<Row[]>([]),
    [w, work] = useState<Row>(),
    [id, setId] = useState(Number(localStorage.farm) || 0),
    [cid, cycle] = useState(0),
    [page, show] = useState(0),
    [menu, toggle] = useState(false),
    [busy, wait] = useState(true),
    [error, fail] = useState(""),
    [success, ok] = useState(""),
    [adding, add] = useState(false),
    [demo, fill] = useState(false);
  const go = (n: number) => {
    if (n !== 9) {
      setInfo(undefined);
      setToken("");
    }
    show(n);
    toggle(false);
    fail("");
    ok("");
    fill(false);
    add(false);
    window.scrollTo(0, 0);
  };
  async function run(fn: () => Promise<void>, msg = "") {
    wait(true);
    fail("");
    ok("");
    try {
      await fn();
      ok(msg);
    } catch (e) {
      window.scrollTo(0, 0);
      fail(e instanceof Error ? e.message : "Unable to save");
    } finally {
      wait(false);
    }
  }
  async function load(i = id) {
    const list = await api("farms");
    const n = list.find((a: Row) => a.id === i)?.id || list[0]?.id || 0;
    const data = n ? await api("farms/" + n) : undefined;
    if (n !== id) cycle(0);
    setFarms(list);
    work(data);
    setId(n);
    localStorage.farm = n;
  }
  useEffect(() => {
    run(() => load());
  }, []);
  const f = w?.profile,
    c = w?.cycles.find((x: Row) => x.id === cid) || w?.cycles[0],
    plan = c?.plan;
  const entries: Row[] = w?.entries || [],
    ranks = entries.filter((x) => x.kind === "ranking"),
    rank = ranks[0],
    hist = entries.filter((x) => x.cycle === c?.id),
    latest = (k: string) => hist.find((x) => x.kind === k)?.data;
  const path = "farms/" + id,
    base = "cycles/" + c?.id + "/";
  function form(
    fields: Spec[],
    label: string,
    submit: (v: Row) => Promise<void>,
    data: Row = {},
    key = "",
    extra?: React.ReactNode,
  ) {
    return (
      <form
        key={label + key + id}
        onSubmit={(e) => {
          e.preventDefault();
          const el = e.currentTarget,
            v = values(el);
          run(async () => {
            await submit(v);
            if (el.isConnected && label !== "Save farm") el.reset();
          }, "Saved successfully");
        }}
      >
        <Fields fields={fields} data={data} />
        {extra}
        <button disabled={busy}>
          {label}
          <ArrowRight size={17} />
        </button>
      </form>
    );
  }
  function next(n: number) {
    return (
      <button className="link" onClick={() => go(n)}>
        {titles[n]} <ChevronRight size={17} />
      </button>
    );
  }
  const profileCard = (
    <article>
      <div className="row">
        <h2>{!f || adding ? "Create a farm" : "Edit farm"}</h2>
        {!f || adding ? (
          <button className="soft" onClick={() => fill(!demo)}>
            {demo ? "Clear example" : "Use example inputs"}
          </button>
        ) : (
          <button className="soft" onClick={() => add(true)}>
            <Plus size={16} />
            New farm
          </button>
        )}
      </div>
      <p>
        {demo ? "Illustrative inputs for a local demonstration. " : ""}
        Coordinates enable weather lookup. N, P, K and pH are needed for crop
        ranking. Use benchmark values only where the scale matches.
      </p>
      {form(
        profile,
        "Save farm",
        async (v) => {
          const a = await api(
            adding || !id ? "farms" : path,
            v,
            adding || !id ? "POST" : "PUT",
          );
          await load(a.id);
          go(0);
        },
        demo ? sample : adding ? {} : f,
        String(demo) + adding,
      )}
      {adding && (
        <button
          className="link"
          onClick={() => {
            add(false);
            fill(false);
          }}
        >
          Cancel
        </button>
      )}
    </article>
  );
  const hero = (
    <section className="hero">
      <small>
        <Leaf size={16} /> {f ? f.season + " season" : "Your farm workspace"}
      </small>
      <h1>{f ? f.name : "Welcome to FasalRakshak"}</h1>
      <p>
        {f ? (
          <>
            <MapPin size={16} /> {f.district}, {f.state} · {f.area} {f.unit}
          </>
        ) : (
          "From choosing a crop to estimating your harvest, keep every field decision in one place."
        )}
      </p>
      {f && (
        <button onClick={() => go(c ? 3 : 2)}>
          {c ? "View cultivation plan" : "Find suitable crops"}{" "}
          <ArrowRight size={17} />
        </button>
      )}
    </section>
  );
  const ranking = (r: Row) => (
    <article key={r.id}>
      <small>
        {day(r.stamp)} · {r.data.season} · {r.data.model}
      </small>
      <h2>Ranked candidates</h2>
      <p>
        {Object.entries(r.data.inputs)
          .map(([k, v]) => k + " " + v)
          .join(" · ")}
      </p>
      {r.data.choices.map((a: Row, i: number) => (
        <div className="candidate" key={a.crop}>
          <b>
            {i + 1}. {a.crop}
          </b>
          <strong>{(a.score * 100).toFixed(1)}% model support</strong>
          <p>
            Typical training row (medians) · pH {a.median.ph} ·{" "}
            {a.median.temperature} °C · {a.median.humidity}% humidity ·{" "}
            {a.median.rainfall} mm
          </p>
        </div>
      ))}
      <p>
        Model support measures agreement with benchmark labels. It cannot
        guarantee success. Season, variety and district suitability are
        untested. Only rice has a reference calendar.
      </p>
      {form(
        [
          ["crop", "Crop", r.data.choices.map((a: Row) => a.crop)],
          ["sowing", "Sowing date", "date"],
        ],
        "Start new cycle",
        async (v) => {
          const a = await api(path + "/cycles", { ...v, ranking: r.id });
          await load();
          cycle(a.id);
          go(3);
        },
        { sowing: w?.today },
        String(r.id),
      )}
    </article>
  );
  const planning = (
    <>
      <article>
        <h2>Soil & climate</h2>
        <p>
          {["N", "P", "K", "ph"]
            .map((k) => k + " " + (f?.[k] ?? "missing"))
            .join(" · ")}{" "}
          {next(1)}
        </p>
        <p>
          Enter representative climate inputs. The benchmark does not specify
          nutrient units or rainfall duration. Avoid substituting today’s rain.
        </p>
        <details>
          <summary>Training ranges</summary>
          {Object.entries(w?.ranges || {}).map(([k, a]: any) => (
            <p key={k}>
              {k} · {a[0].toFixed(3)} – {a[1].toFixed(3)}
            </p>
          ))}
        </details>
        {form(
          climate,
          "Rank crops",
          async (v) => {
            await api(path + "/recommend", v);
            await load();
          },
          rank?.data.inputs,
          String(rank?.id),
        )}
      </article>
      {ranks.map(ranking)}
    </>
  );
  const [rain, setRain] = useState<Row>(),
    [region, choose] = useState("");
  const lastWeather = latest("weather");
  const wx =
    lastWeather &&
    ((lastWeather.source === "Manual" &&
      lastWeather.location === f?.district) ||
      (lastWeather.source === "Open-Meteo" &&
        lastWeather.lat === f?.lat &&
        lastWeather.lon === f?.lon))
      ? lastWeather
      : undefined;
  const obs = hist.filter((x) => x.kind === "note");
  const schedule = c?.schedule;
  const tasks: Row[] = [];
  for (const a of [
    ...hist.filter((x) => x.kind === "task").map((x) => x.data),
    ...(schedule?.tasks || []),
  ])
    if (!tasks.some((t) => a.due === t.due && a.title === t.title))
      tasks.push(a);
  tasks.sort((a, b) => a.due.localeCompare(b.due));
  const pending = tasks.filter((x) => !x.done);
  async function save(k: string, v: Row) {
    await api(base + k, v);
    await load();
  }
  const forecast = wx?.forecast?.length > 0 && (
    <div className="forecast">
      {wx.forecast.map((d: Row) => (
        <div key={d.day}>
          <b>{day(d.day).slice(0, 6)}</b>
          <CloudSun />
          <span>
            {d.low}–{d.high}°C
          </span>
          <strong>{d.rain} mm</strong>
        </div>
      ))}
    </div>
  );
  const weatherInfo = (a: Row) =>
    a ? (
      <>
        <h2>
          {a.temperature} °C · {a.humidity}% RH
        </h2>
        <p>
          {a.rain} mm rain (
          {a.source === "Manual" ? "past 24 h" : "current interval"}) · Wind{" "}
          {a.wind == null ? "unknown" : a.wind + " km/h"}
          <br />
          {a.source} · {a.location || a.lat + ", " + a.lon} ·{" "}
          {a.time.slice(0, 16).replace("T", " ")} IST
        </p>
      </>
    ) : (
      <p>No saved weather. Fetch a forecast or enter a reading in Monitor.</p>
    );
  const manage = c && (
    <>
      <article>
        <small>
          {plan.crop} · {plan.season} · sown {day(plan.sowing)}
        </small>
        <h2>{schedule.stage}</h2>
        {schedule.reference ? (
          <>
            <p>
              Illustrative IR64 tropical rice calendar. Check variety, season
              and local conditions before changing field work. Maturity review
              around {day(schedule.tasks[3].due)}.{" "}
              <a href={schedule.reference}>Rice field school guide</a>
            </p>
            <div className="timeline">
              {schedule.tasks.map((t: Row) => (
                <div key={t.due}>
                  <small>{day(t.due)}</small>
                  {t.title}
                </div>
              ))}
            </div>
          </>
        ) : (
          <p>
            No validated calendar for this crop. Add locally confirmed
            activities below.
          </p>
        )}
        {wx && (
          <>
            <p>Latest saved weather for planning</p>
            {weatherInfo(wx)}
            {forecast}
          </>
        )}
        {next(4)}
      </article>
      <article>
        <h2>Activity reminders</h2>
        <p>
          {pending.length} open · Mark a task complete after checking the field.
        </p>
        {tasks.map((t) => (
          <label className="task" key={t.title + t.due}>
            <input
              type="checkbox"
              disabled={busy}
              checked={!!t.done}
              onChange={() => run(() => save("tasks", { ...t, done: !t.done }))}
            />
            {t.title}
            <span>
              {!t.done && t.due <= w!.today ? "Due · " : ""}
              {day(t.due)}
            </span>
          </label>
        ))}
        {form(
          [
            ["title", "Activity", "text"],
            ["due", "Due date", "date"],
          ],
          "Add activity",
          (v) => save("tasks", { ...v, done: false }),
        )}
      </article>
    </>
  );
  const monitor = c && (
    <>
      <article>
        <div className="row">
          <h2>Latest saved weather</h2>
          <button
            disabled={busy}
            onClick={() => run(() => save("weather", {}), "Forecast loaded")}
          >
            <CloudSun />
            Get forecast
          </button>
        </div>
        <p>
          Uses your coordinates with{" "}
          <a href="https://open-meteo.com/">Open-Meteo</a>. Cached for 15 min.
          The latest entry replaces the previous one for screening. Check the
          timestamp before use. Forecast totals cover each calendar day in IST.
        </p>
        {weatherInfo(wx)}
        {forecast}
        <h3>Enter a reading</h3>
        {form(
          [
            ...climate.slice(0, 2),
            ["rain", "Rain in past 24 h (mm)", "number", 0, 5000],
            ["wind", "Wind (km/h)?", "number", 0, 500],
          ],
          "Save weather",
          (v) => save("manual", v),
        )}
        <details>
          <summary>Weather history</summary>
          {hist
            .filter((x) => x.kind === "weather")
            .map((x) => (
              <div className="line" key={x.id}>
                {weatherInfo(x.data)}
              </div>
            ))}
        </details>
      </article>
      <article>
        <h2>Crop observations</h2>
        {form(
          [
            [
              "condition",
              "Condition",
              ["Normal", "Wilting", "Standing water", "Discoloration", "Other"],
            ],
            ["note", "Field note", "text"],
          ],
          "Save observation",
          (v) => save("notes", v),
        )}
        {!obs.length ? (
          <p>No observations for this cycle.</p>
        ) : (
          obs.map((x) => (
            <div className="line" key={x.id}>
              <small>{day(x.stamp)}</small>
              <b>{x.data.condition}</b> · {x.data.note}
            </div>
          ))
        )}
        {next(5)}
      </article>
      <article>
        <h2>Historical rainfall</h2>
        <p>
          India, 1901–2015 · Annual subdivision totals, assumed mm. Gaps
          indicate unavailable records. Choose the region manually.
        </p>
        {!rain ? (
          <button
            className="soft"
            onClick={() =>
              run(async () => {
                const d = await api("history");
                setRain(d);
                choose(Object.keys(d)[0]);
              })
            }
          >
            View archive
          </button>
        ) : (
          <>
            <select
              aria-label="Subdivision"
              value={region}
              onChange={(e) => choose(e.target.value)}
            >
              {Object.keys(rain).map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
            <div className="bars">
              {Array.from({ length: 115 }, (_, i) => {
                const v = rain[region].find(
                  (x: number[]) => x[0] === 1901 + i,
                )?.[1];
                return (
                  <div
                    key={i}
                    title={1901 + i + " · " + (v ?? "missing")}
                    style={{
                      height:
                        ((v || 0) /
                          Math.max(
                            ...rain[region].map((x: number[]) => x[1]),
                          )) *
                          100 +
                        "%",
                    }}
                  />
                );
              })}
            </div>
            <div className="row">
              1901{" "}
              <span>
                Peak {Math.max(...rain[region].map((x: number[]) => x[1]))} mm
              </span>
              2015
            </div>
          </>
        )}
      </article>
    </>
  );
  const alert = w?.alerts[c?.id],
    risks: Row[] = alert?.risks || [];
  function advice(act: boolean) {
    return (
      c && (
        <>
          <article>
            <small>
              {plan.crop} · {schedule.stage}
            </small>
            <h2>{act ? "Options to review" : "Weather & field checks"}</h2>
            <p>
              {alert.status} Only heavy daily rain and reports of standing water
              are screened. No disease diagnosis or damage forecast.
            </p>
            {weatherInfo(wx)}
            <p>
              {obs.length
                ? day(obs[0].stamp) +
                  " · " +
                  obs[0].data.condition +
                  " · " +
                  obs[0].data.note
                : "No observations recorded."}
            </p>
            {next(4)}
          </article>
          {risks.map((a, i) => (
            <article className="notice" key={i}>
              <small>
                {day(a.day)} · {a.stage}
              </small>
              <h2>{a.title}</h2>
              <p>
                {a.reason} <a href={a.source}>IMD reference</a>
              </p>
              {act && (
                <>
                  <h3>{a.action}</h3>
                  <p>
                    <a href={a.guide}>Regional advisory examples</a> · Local
                    suitability requires confirmation. You decide what to do.
                  </p>
                  {next(3)}
                </>
              )}
            </article>
          ))}
          {!risks.length && (
            <article>
              <h3>No alerts from available inputs</h3>
              <p>
                Continue recording field changes and check local advisories.
              </p>
            </article>
          )}
          {next(act ? 7 : 6)}
        </>
      )
    );
  }
  const expenses = [
    "seed",
    "fertilizer",
    "labour",
    "irrigation",
    "transport",
    "other",
  ];
  const estimate = latest("estimate");
  function outcome(a: Row) {
    return (
      <>
        <p>
          {a.area} {a.unit} × {a.inputs.yield_rate} {a.inputs.yield_unit} at{" "}
          {a.inputs.price} {a.inputs.price_unit} · Units converted before
          calculation.
        </p>
        <div className="numbers">
          {Object.entries({
            Production: a.kg.toLocaleString("en-IN") + " kg",
            Revenue: money(a.revenue),
            "Total expenses": money(a.cost),
            "Net outcome": money(a.net),
            ROI: a.roi == null ? "Undefined" : a.roi.toFixed(2) + "%",
            "Break-even / kg":
              a.breakeven == null ? "Undefined" : money(a.breakeven),
          }).map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <h3>{v as string}</h3>
            </div>
          ))}
        </div>
        {expenses.map((k) => (
          <div className="expense" key={k}>
            {k}
            <meter min={0} max={a.cost || 1} value={a.costs[k]} />
            {money(a.costs[k])}
          </div>
        ))}
      </>
    );
  }
  const finance = (
    <>
      <article>
        <h2>
          Harvest scenario · {f?.area} {f?.unit}
        </h2>
        <p>
          Use the whole cultivated area from Farms. Enter a yield assumption and
          costs in rupees, including zero where appropriate. This calculator
          assumes the full harvest sells at one price. A quintal is 100 kg.
        </p>
        {form(
          [
            ["yield_rate", "Expected yield", "number", 0, 1000000],
            [
              "yield_unit",
              "Yield unit",
              ["t/ha", "kg/ha", "quintal/ha", "kg/acre"],
            ],
            ["price", "Selling price", "number"],
            [
              "price_unit",
              "Price unit",
              ["INR/kg", "INR/quintal", "INR/tonne"],
            ],
            ...expenses.map(
              (k): Spec => [
                k,
                k[0].toUpperCase() + k.slice(1) + " (₹)",
                "number",
              ],
            ),
          ],
          "Calculate & save",
          (v) => save("estimates", v),
          estimate?.inputs,
          String(hist.length),
        )}
      </article>
      {estimate && (
        <article>
          <h2>Latest estimate</h2>
          {outcome(estimate)}
          <p>
            ROI needs nonzero costs and break-even price needs production.
            Actual yield and sale prices can vary.
          </p>
          {next(8)}
        </article>
      )}
    </>
  );
  const selected = entries.find((x) => x.id === plan?.ranking)?.data;
  function download() {
    const text = [
      "FasalRakshak | " + f.name + " | " + w?.today,
      plan.crop +
        " · " +
        plan.season +
        " · " +
        plan.sowing +
        " · " +
        schedule.stage,
      "Ranking reflects a benchmark only. Local suitability and season unverified. Calendar indicative only. Check weather timestamps. Advisory options require local review. Estimates assume sale of all production and farmer-entered yield. Monetary amounts in INR, production in kg, ROI in %, break-even in INR/kg.",
      JSON.stringify(
        {
          currentProfile: f,
          plan,
          selected,
          schedule,
          tasks,
          alert,
          history: hist,
        },
        null,
        2,
      ),
    ].join("\n\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([text], { type: "text/plain;charset=utf-8" }),
    );
    a.download = "FasalRakshak-cycle-" + c.id + ".txt";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }
  const reports = c && (
    <>
      <article>
        <div className="row">
          <h2>
            {f.name} · {plan.crop}
          </h2>
          <button onClick={download}>
            <Download size={16} />
            Download summary
          </button>
        </div>
        <p>
          {plan.season} · Sowing {day(plan.sowing)} · {schedule.stage}{" "}
          (indicative) · {pending.length} open tasks
        </p>
        <p>
          Benchmark candidates ·{" "}
          {selected?.choices.map((x: Row) => x.crop).join(", ")} · Season
          suitability untested.
        </p>
        {weatherInfo(wx)}
        <p>
          {obs.length} observations · {risks.length} alerts · {alert.status}
        </p>
        {risks.map((x) => (
          <p key={x.title + x.day}>
            {x.reason} {x.action}
          </p>
        ))}
        <p>
          Export contains farm details and field notes. Keep it private. Saved
          scenarios use the area at entry and assume all production sells.
        </p>
      </article>
      {hist
        .filter((x) => x.kind === "estimate")
        .map((x) => (
          <article key={x.id}>
            <h2>Estimate · {day(x.stamp)}</h2>
            {outcome(x.data)}
          </article>
        ))}
      {!estimate && next(7)}
    </>
  );
  const dashboard = (
    <>
      {hero}
      <div className="grid">
        {[
          [
            "Selected crop",
            plan?.crop || "Choose your crop",
            c
              ? schedule.stage + " · Indicative stage"
              : "Rank crops with soil and climate data.",
            c ? 3 : 2,
          ],
          [
            "Latest recommendation",
            rank?.data.choices[0].crop || "Awaiting inputs",
            rank
              ? "Benchmark ranking · " + day(rank.stamp)
              : "No ranking saved for this farm.",
            2,
          ],
          [
            "Weather",
            wx
              ? wx.temperature + " °C · " + wx.humidity + "% RH"
              : "No weather saved",
            wx
              ? wx.source +
                " · " +
                wx.time.slice(0, 16).replace("T", " ") +
                " IST"
              : "Save a forecast or manual reading.",
            4,
          ],
          [
            "Field checks",
            alert
              ? risks.length === 1
                ? "1 alert"
                : risks.length + " alerts"
              : "Awaiting data",
            alert?.status || "Select a cycle to review risks.",
            5,
          ],
          [
            "Next activity",
            pending[0]?.title || "No open tasks",
            pending.length
              ? day(pending[0].due) + " · " + pending.length + " open"
              : "Plan activities by sowing date.",
            3,
          ],
          [
            "Estimated net",
            estimate ? money(estimate.net) : "No estimate yet",
            estimate
              ? "Farmer scenario · " +
                estimate.kg.toLocaleString("en-IN") +
                " kg"
              : "Compare sale revenue and costs.",
            7,
          ],
        ].map(([label, value, desc, n]: any) => {
          const Icon = icons[n];
          return (
            <article key={label}>
              <small>
                <Icon size={19} />
                {label}
              </small>
              <h2>{value}</h2>
              <p>{desc}</p>
              {next(n)}
            </article>
          );
        })}
      </div>
    </>
  );
  const [token, setToken] = useState(""),
    [info, setInfo] = useState<Row>();
  async function unlock(t: string) {
    setInfo(await api("admin", undefined, "GET", t));
    setToken(t);
  }
  async function change(k: string, v?: Row) {
    await api("admin/" + k, v, v ? "PUT" : "DELETE", token);
    await unlock(token);
  }
  const m = info?.model;
  const admin = !info ? (
    <article>
      <h2>Administrator access</h2>
      <p>Use the private key in data/admin.key on this computer.</p>
      {form([["key", "Administrator key", "password"]], "Unlock", (v) =>
        unlock(v.key),
      )}
    </article>
  ) : (
    <>
      <article>
        <div className="row">
          <h2>System settings</h2>
          <button
            className="soft"
            onClick={() => {
              setInfo(undefined);
              setToken("");
            }}
          >
            Lock
          </button>
        </div>
        <p>
          API online · Model {info.loaded ? "loaded" : "unavailable"} · SQLite
          local workspace
        </p>
        <label className="task">
          <input
            type="checkbox"
            checked={info.config.online}
            disabled={busy}
            onChange={() =>
              run(() => change("config", { online: !info.config.online }))
            }
          />
          Allow online weather requests
        </label>
      </article>
      <article>
        <h2>Dataset inventory</h2>
        <p>
          Match compares the current file with its recorded hash. Provenance
          still requires independent review.
        </p>
        {Object.entries(info.inventory).map(([name, d]: any) => (
          <details key={name}>
            <summary>
              {name} · {d.status}
            </summary>
            <p>
              {d.rows} rows × {d.columns} · {d.missing} missing cells ·{" "}
              {d.duplicates} duplicates
            </p>
            {Object.keys(d.fields).join(", ")}
          </details>
        ))}
      </article>
      <article>
        <h2>Model evaluation</h2>
        <p>
          {m.winner} selected by five-fold macro F1 on 1,760 rows. Other columns
          use 440 stratified test rows. Precision, recall and F1 are macro
          averages.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Classifier",
                  "CV F1",
                  "Accuracy",
                  "Precision",
                  "Recall",
                  "F1",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(m.table).map(([k, v]: any) => (
                <tr key={k}>
                  <th>{k}</th>
                  {["cv", "accuracy", "precision", "recall", "f1"].map((x) => (
                    <td key={x}>{v[x].toFixed(4)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h3>Forest feature importance</h3>
        <p>
          Mean decrease in impurity across trees. This does not explain cause or
          an individual decision.
        </p>
        {Object.entries(m.importance).map(([k, v]: any) => (
          <div key={k} className="expense">
            {k}
            <meter value={v} />
            {(100 * v).toFixed(1)}%
          </div>
        ))}
        <details>
          <summary>Confusion matrix · Actual rows × predicted columns</summary>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Crop</th>
                  {m.labels.map((x: string) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {m.matrix.map((r: number[], i: number) => (
                  <tr key={i}>
                    <th>{m.labels[i]}</th>
                    {r.map((v, j) => (
                      <td
                        style={{
                          background: v
                            ? i === j
                              ? "#cdeec8"
                              : "#ffdba0"
                            : "",
                        }}
                        key={j}
                      >
                        {v}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
        <h3>Supported labels</h3>
        <p>{m.labels.join(" · ")}</p>
        <p>
          Balanced benchmark only. No field validation, season or location
          features. Yield data shows target leakage.
        </p>
      </article>
      <article>
        <h2>Dataset & advisory register</h2>
        <p>
          Reuse a name to update its note. Entries record manual review only.
          Published rules and raw files remain unchanged.
        </p>
        {form(
          [
            ["name", "Reference name", "text"],
            ["note", "Source or review note", "text"],
            ["verified", "Reviewed", ["No", "Yes"]],
          ],
          "Save reference",
          (v) => change("references", { ...v, verified: v.verified === "Yes" }),
        )}
        {info.records.map((x: Row) => (
          <div className="row line" key={x.name}>
            {x.name} · {x.note} · {x.verified ? "Reviewed" : "Pending"}
            <button
              className="soft"
              onClick={() =>
                confirm("Remove this register entry?") &&
                run(() =>
                  change("references?name=" + encodeURIComponent(x.name)),
                )
              }
            >
              Remove
            </button>
          </div>
        ))}
      </article>
    </>
  );

  const modules: Record<string, React.ReactNode> = {
    Overview: dashboard,
    Farms: profileCard,
    Plan: planning,
    Manage: manage,
    Monitor: monitor,
    Predict: advice(false),
    Act: advice(true),
    Assess: finance,
    Reports: reports,
    Administration: admin,
  };
  return (
    <div className="shell">
      <aside className={menu ? "open" : ""}>
        <div className="brand">
          <Sprout />
          FasalRakshak
          <button
            className="mobile"
            aria-label="Close"
            onClick={() => toggle(false)}
          >
            <X />
          </button>
        </div>
        {pages.map((p, i) => {
          const Icon = icons[i];
          return (
            <div key={p}>
              {[0, 2, 8].includes(i) && (
                <small>
                  {i === 0
                    ? "Workspace"
                    : i === 2
                      ? "Crop cycle"
                      : "Records & tools"}
                </small>
              )}
              <button
                className={page === i ? "active" : ""}
                disabled={busy}
                onClick={() => go(i)}
              >
                <Icon size={19} />
                {p}
                {caption[i] && <span>{caption[i]}</span>}
              </button>
            </div>
          );
        })}
        <footer>
          <i /> Local workspace
        </footer>
      </aside>
      <main>
        <header>
          <button
            className="mobile"
            aria-label="Navigation"
            onClick={() => toggle(true)}
          >
            <Menu />
          </button>
          <h2>{titles[page]}</h2>
          {id > 0 && (
            <select
              aria-label="Selected farm"
              value={id}
              disabled={busy}
              onChange={(e) => {
                const n = +e.target.value;
                run(async () => {
                  await load(n);
                  go(0);
                });
              }}
            >
              {farms.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.profile.name}
                </option>
              ))}
            </select>
          )}
        </header>
        <div className="content" key={page + "-" + id + "-" + c?.id}>
          {error && (
            <p role="alert">
              {error}{" "}
              <button className="link" onClick={() => run(() => load())}>
                Reload data
              </button>
            </p>
          )}
          {success && <p role="status">{success}</p>}
          {busy && <progress />}
          {c && page !== 1 && page !== 9 && (
            <div className="row context">
              <small>Active view</small>
              <select
                aria-label="Viewed cycle"
                value={c.id}
                disabled={busy}
                onChange={(e) => cycle(+e.target.value)}
              >
                {w?.cycles.map((a: Row) => (
                  <option key={a.id} value={a.id}>
                    #{a.id} · {a.plan.crop} · {day(a.plan.sowing)} ·{" "}
                    {a.plan.season}
                  </option>
                ))}
              </select>
            </div>
          )}
          {!f && page !== 9 ? (
            !busy && (
              <>
                {hero}
                {profileCard}
              </>
            )
          ) : page >= 3 && page <= 8 && !c ? (
            <article>
              <h2>Start a crop cycle</h2>
              <p>Select a crop and sowing date in Plan first.</p>
              {next(2)}
            </article>
          ) : (
            modules[pages[page]]
          )}
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
