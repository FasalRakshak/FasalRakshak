import { authorization, clearSession } from "./session";
import { useRef, useState } from "react";
import { LocateFixed, PencilLine } from "lucide-react";
export async function api(
  path: string,
  body?: any,
  method = body ? "POST" : "GET",
  token = "",
) {
  const r = await fetch("/api/" + path, {
    method,
    headers: {
      ...(await authorization()),
      "Content-Type": "application/json",
      "X-Admin": token,
    },
    body: JSON.stringify(body),
  });
  if (r.status === 401) clearSession();
  const d = await r.json();
  if (!r.ok)
    throw Error(
      typeof d.detail === "string"
        ? d.detail
        : d.detail
            ?.map((x: any) => x.loc.slice(1).join(" ") + " " + x.msg)
            .join(", ") || "Request failed",
    );
  return d;
}
export type Row = Record<string, any>;
export type Spec = [string, string, string | string[], number?, number?];
export const profile: Spec[] = [
  ["name", "Farm name", "text"],
  ["farmer", "Farmer name", "text"],
  ["state", "State", "text"],
  ["district", "District", "text"],
  ["area", "Cultivated area", "number", 0.000001, 100000],
  ["unit", "Area unit", ["ha", "acre"]],
  ["soil", "Soil type", "text"],
  ["irrigation", "Irrigation", ["Unknown", "Available", "Rainfed"]],
  ["season", "Season", ["Kharif", "Rabi", "Zaid", "Other"]],
  ["lat", "Latitude?", "number", -90, 90],
  ["lon", "Longitude?", "number", -180, 180],
  ["N", "Nitrogen?", "number"],
  ["P", "Phosphorus?", "number"],
  ["K", "Potassium?", "number"],
  ["ph", "Soil pH?", "number", 0, 14],
];
export function DatasetCredits() {
  return (
    <a
      href="https://github.com/FasalRakshak/FasalRakshak/blob/main/DATASET_LICENSES.md"
      target="_blank"
      rel="noreferrer"
    >
      Data sources &amp; licenses
    </a>
  );
}

function FarmLocation({ data }: { data: Row }) {
  const [message, setMessage] = useState("");
  const [pending, setPending] = useState(false);
  const request = useRef(0);
  function cancel() {
    request.current++;
    setPending(false);
    setMessage("");
  }
  function detect(form: HTMLFormElement) {
    if (!window.isSecureContext || !navigator.geolocation) {
      setMessage(
        "Location needs HTTPS or localhost. Enter the coordinates below.",
      );
      return;
    }
    const ticket = ++request.current;
    const active = () => form.isConnected && request.current === ticket;
    const input = (key: string) =>
      form.elements.namedItem(key) as HTMLInputElement;
    setPending(true);
    setMessage("Waiting for your location…");
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        if (!active()) return;
        const lat = +coords.latitude.toFixed(4),
          lon = +coords.longitude.toFixed(4);
        input("lat").value = String(lat);
        input("lon").value = String(lon);
        const accuracy =
          "Estimated accuracy ±" + Math.round(coords.accuracy) + " m. ";
        setMessage(accuracy + "Checking the nearest town…");
        let hint = "Check the farm’s state and district.";
        try {
          const place = await api("location", { lat, lon });
          if (!active()) return;
          if (place.city) {
            hint =
              "Near " +
              [place.city, place.state].filter(Boolean).join(", ") +
              (place.district
                ? ". Suggested district: " +
                  place.district +
                  ". Check before saving."
                : ". No district match. Enter the district manually.");
            const state = input("state"),
              district = input("district");
            if (!state.value.trim() && !district.value.trim() && place.state)
              state.value = place.state;
            if (
              !district.value.trim() &&
              state.value.trim().toLowerCase() === place.state?.toLowerCase() &&
              place.district
            )
              district.value = place.district;
          }
        } catch {
          // Coordinates are still usable when a place name is unavailable.
        }
        if (active()) {
          setPending(false);
          setMessage(
            accuracy + hint + " Save the farm to keep these coordinates.",
          );
        }
      },
      (error) => {
        if (!active()) return;
        setPending(false);
        setMessage(
          (error.code === 1
            ? "Location permission denied."
            : "Couldn’t get a location.") +
            " Enter the farm coordinates below or use manual weather in Monitor.",
        );
      },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 0 },
    );
  }
  return (
    <fieldset className="farmLocation">
      <legend>Farm location & updates</legend>
      <p>
        At the farm? Allow a one-time location check. You can edit the
        coordinates before saving.
      </p>
      <div className="conditionActions">
        <button
          type="button"
          className="soft"
          disabled={pending}
          onClick={(e) => detect(e.currentTarget.form!)}
        >
          <LocateFixed size={17} /> Use my location
        </button>
        <button
          type="button"
          className="link"
          onClick={(e) => {
            cancel();
            (
              e.currentTarget.form!.elements.namedItem(
                "lat",
              ) as HTMLInputElement
            ).focus();
          }}
        >
          <PencilLine size={16} /> Enter coordinates
        </button>
      </div>
      <div aria-live="polite">
        {message && (
          <p>
            {message}{" "}
            <a
              href="https://www.geonames.org/"
              target="_blank"
              rel="noreferrer"
            >
              GeoNames
            </a>
            {" · "}
            <DatasetCredits />
          </p>
        )}
      </div>
      <div onInput={cancel}>
        <Fields fields={profile.slice(9, 11)} data={data} />
      </div>
      <label className="task">
        <input
          type="checkbox"
          name="auto_weather"
          value="true"
          defaultChecked={!!data.auto_weather}
        />
        Automatically update weather and air quality
      </label>
      <p>
        Every 15 minutes while this farm is open. Updates share saved
        coordinates with Open-Meteo and OpenAQ if connected, and the state with
        data.gov.in if connected. Uncheck and save to stop.
      </p>
    </fieldset>
  );
}

export function Fields({ fields, data = {} }: { fields: Spec[]; data?: Row }) {
  if (fields === profile) {
    return (
      <>
        <FarmLocation data={data} />
        <fieldset>
          <legend>Farm details</legend>
          <Fields fields={fields.slice(0, 9)} data={data} />
        </fieldset>
        <fieldset>
          <legend>Soil measurements</legend>
          <Fields fields={fields.slice(11)} data={data} />
        </fieldset>
      </>
    );
  }
  if (fields.length > 4 && fields[0][0] === "yield_rate") {
    return (
      <>
        <fieldset>
          <legend>Yield and sale price</legend>
          <Fields fields={fields.slice(0, 4)} data={data} />
        </fieldset>
        <fieldset>
          <legend>Expenses for the whole farm</legend>
          <Fields fields={fields.slice(4)} data={data} />
        </fieldset>
      </>
    );
  }
  return (
    <div className="fields">
      {fields.map(([k, l, t, min = 0, max = 1e9]) => {
        const props = {
          name: k,
          required: !l.endsWith("?"),
          defaultValue: data[k] ?? "",
        };
        return (
          <label key={k}>
            {l.replace("?", " (optional)")}
            {Array.isArray(t) ? (
              <select {...props}>
                {t.map((a) => (
                  <option key={a}>{a}</option>
                ))}
              </select>
            ) : (
              <input
                {...props}
                type={t}
                maxLength={120}
                {...(t === "number" ? { step: "any", min, max } : {})}
              />
            )}
          </label>
        );
      })}
    </div>
  );
}
export function values(f: HTMLFormElement) {
  return Object.fromEntries(
    [...new FormData(f)].map(([k, v]) => [k, v === "" ? null : v]),
  );
}
