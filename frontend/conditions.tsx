import {
  useEffect,
  useRef,
  useState,
  type Dispatch,
  type SetStateAction,
} from "react";
import { MapPin, RefreshCw, Wind } from "lucide-react";
import { api, type Row } from "./forms";

const interval = 15 * 60 * 1000;
const stamp = (time: string) => time.slice(0, 16).replace("T", " ") + " IST";

type Result = {
  key: string;
  loading?: boolean;
  air?: Row;
  weather?: Row;
  issue?: string;
};

export function useConditions(
  id: number,
  cycle: number | undefined,
  workspace: Row | undefined,
  setWorkspace: Dispatch<SetStateAction<Row | undefined>>,
) {
  const f = workspace?.profile;
  const current = !cycle || cycle === workspace?.cycles[0]?.id;
  const located = f?.lat != null && f?.lon != null;
  const auto = Boolean(current && located && f?.auto_weather);
  const key = JSON.stringify([
    id,
    cycle,
    current,
    f?.state,
    f?.district,
    f?.lat,
    f?.lon,
    auto,
  ]);
  const [result, setResult] = useState<Result>({ key: "" });
  const run = useRef<() => void>(() => {});
  const latest = useRef(workspace);
  latest.current = workspace;

  useEffect(() => {
    let closed = false,
      pending = false,
      last = 0;
    const path = "farms/" + id;
    function patch(update: Partial<Result>) {
      if (!closed)
        setResult((prev) => ({
          ...(prev.key === key ? prev : { key }),
          ...update,
        }));
    }
    async function refresh(automatic: boolean) {
      if (
        closed ||
        pending ||
        !located ||
        (automatic && (!auto || document.hidden))
      )
        return;
      const snapshot = latest.current;
      pending = true;
      last = Date.now();
      patch({ loading: true, issue: undefined });
      // Weather can update alerts even if a station is slow or unavailable.
      async function browserForecast(target: string, data: Row) {
        const { latitude: lat, longitude: lon } = data.browser;
        if (
          closed ||
          lat !== snapshot?.profile.lat ||
          lon !== snapshot?.profile.lon
        )
          throw Error("Farm changed. Please reload.");
        let report;
        try {
          const response = await fetch(
            "https://api.open-meteo.com/v1/forecast?" +
              new URLSearchParams(data.browser),
            {
              credentials: "omit",
              referrerPolicy: "no-referrer",
              signal: AbortSignal.timeout(12000),
            },
          );
          if (!response.ok) throw Error();
          report = await response.json();
        } catch {
          throw Error(
            "Open-Meteo is unavailable. Retry later or enter a manual reading in Monitor.",
          );
        }
        if (closed) throw Error("Farm changed.");
        return api(target, { lat, lon, report, previous: data.previous });
      }
      async function weather() {
        if (!cycle) return;
        const mode = automatic ? "automatic=true" : "refresh=true";
        const endpoint =
          "cycles/" + cycle + "/weather?" + mode + "&allow_browser=true";
        const first = await api(endpoint, {});
        const entry = first.browser
          ? await browserForecast(endpoint, first)
          : first;
        if (closed || latest.current !== snapshot) return;
        const saved = snapshot?.entries.find(
          (e: Row) => e.cycle === cycle && e.kind === "weather",
        );
        if (
          saved?.id !== entry.id ||
          snapshot?.today !== entry.data.time.slice(0, 10)
        ) {
          const updated = await api(path);
          if (!closed)
            setWorkspace((prev) => (prev === snapshot ? updated : prev));
        }
      }
      async function atmosphere() {
        const data = await api(
          path + "/conditions?automatic=" + automatic + "&preview=" + !cycle,
          {},
        );
        patch({ air: data.air });
        if (data.browser) {
          try {
            const preview = await browserForecast(
              path + "/preview?automatic=" + automatic,
              data,
            );
            patch({ weather: preview });
            return;
          } catch (error) {
            return error instanceof Error ? error.message : data.error;
          }
        }
        patch({ weather: data.weather });
        return data.error as string | undefined;
      }
      const requests = await Promise.allSettled([weather(), atmosphere()]);
      const failed = requests.find((r) => r.status === "rejected");
      if (requests[1].status === "rejected")
        patch({ air: undefined, weather: undefined });
      patch({
        loading: false,
        issue: failed
          ? failed.reason?.message || "Couldn’t update. Check your connection."
          : requests[1].status === "fulfilled"
            ? requests[1].value
            : undefined,
      });
      pending = false;
    }
    run.current = () => void refresh(false);
    const check = () => {
      if (Date.now() - last >= interval) void refresh(true);
    };
    const resume = () => void refresh(true);
    let timer: number | undefined;
    if (auto) {
      resume();
      timer = window.setInterval(check, 30000);
      document.addEventListener("visibilitychange", check);
      window.addEventListener("online", resume);
    }
    return () => {
      closed = true;
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", check);
      window.removeEventListener("online", resume);
    };
  }, [key, auto, id, cycle, located, setWorkspace]);
  return {
    ...(result.key === key ? result : { key }),
    located,
    auto,
    current,
    refresh: () => run.current(),
  };
}

export function Conditions({
  live,
  edit,
  busy,
  manual,
}: {
  live: ReturnType<typeof useConditions>;
  edit: () => void;
  busy: boolean;
  manual: boolean;
}) {
  return (
    <div className="conditions">
      <div className="conditionActions">
        {live.located && (
          <button
            className="soft"
            disabled={busy || live.loading}
            onClick={live.refresh}
          >
            <RefreshCw size={16} />
            {live.loading ? "Updating…" : "Refresh now"}
          </button>
        )}
        <button className="link" onClick={edit}>
          <MapPin size={16} />
          Location & updates
        </button>
      </div>
      <div aria-live="polite">
        <p>
          {!live.located
            ? "Add farm coordinates for online updates."
            : !live.current
              ? "Automatic updates are paused for older cycles."
              : live.auto
                ? "Auto updates on · Every 15 minutes while open."
                : "Automatic updates are off."}
          {live.located &&
            !live.auto &&
            " Refresh now uses your saved location for weather and air quality."}
          {manual &&
            live.located &&
            " Your manual reading takes priority today. Refresh now replaces it."}
        </p>
        {live.issue && <p className="updateError">{live.issue}</p>}
      </div>
    </div>
  );
}

export function AirReadings({ air }: { air?: Row }) {
  const estimate = air?.model;
  if (!estimate) return null;
  return (
    <section className="airReadings" aria-label="Air quality">
      <div>
        <h3>
          <Wind size={18} /> Air quality
        </h3>
        {estimate.error ? (
          <p>Model estimate · {estimate.error}</p>
        ) : (
          <>
            <div className="airValues">
              <div>
                US AQI<b>{estimate.aqi}</b>
              </div>
              <div>
                PM2.5<b>{estimate.pm25} µg/m³</b>
              </div>
              <div>
                PM10<b>{estimate.pm10} µg/m³</b>
              </div>
            </div>
            <p>Model estimate · {stamp(estimate.time)}</p>
          </>
        )}
        <p>
          <a
            href="https://atmosphere.copernicus.eu/"
            target="_blank"
            rel="noreferrer"
          >
            CAMS ENSEMBLE
          </a>{" "}
          via{" "}
          <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">
            Open-Meteo
          </a>
        </p>
      </div>
      {(["openaq", "cpcb"] as const).map((k) => {
        const station = air?.[k];
        if (!station) return null;
        const aq = k === "openaq";
        return (
          <div key={k} className="station">
            <a
              href={
                aq
                  ? "https://explore.openaq.org/"
                  : "https://data.gov.in/catalog/real-time-air-quality-index"
              }
              target="_blank"
              rel="noreferrer"
            >
              {aq ? "OpenAQ" : "CPCB · data.gov.in"}
            </a>
            {station.error ? (
              <p>{station.error}</p>
            ) : (
              <>
                <b>
                  {aq
                    ? "PM2.5 " + station.value + " µg/m³"
                    : "Reported PM2.5 average " + station.value}
                </b>
                {!aq && (
                  <p>
                    The source gives no unit for this average. Avoid comparing
                    it directly with µg/m³ or US AQI.
                  </p>
                )}
                <p>
                  {station.station} · {station.km} km away
                </p>
                <p>
                  {station.provider && station.provider + " · "}
                  {stamp(station.time)}
                </p>
              </>
            )}
          </div>
        );
      })}
    </section>
  );
}

export function CopyClimate({ data }: { data: Row }) {
  return (
    <div className="conditionActions">
      <button
        className="soft"
        type="button"
        onClick={(e) => {
          const form = e.currentTarget.form!;
          for (const k of ["temperature", "humidity"])
            (form.elements.namedItem(k) as HTMLInputElement).value = String(
              data[k],
            );
        }}
      >
        Use temperature & humidity
      </button>
      <small>
        {data.temperature}°C · {data.humidity}% RH · {data.source} ·{" "}
        {stamp(data.time)}
      </small>
    </div>
  );
}
