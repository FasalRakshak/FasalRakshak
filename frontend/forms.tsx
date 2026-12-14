export async function api(
  path: string,
  body?: any,
  method = body ? "POST" : "GET",
  token = "",
) {
  const r = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-Admin": token },
    body: JSON.stringify(body),
  });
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
export function Fields({ fields, data = {} }: { fields: Spec[]; data?: Row }) {
  if (fields === profile) {
    return (
      <>
        <fieldset>
          <legend>Farm details</legend>
          <Fields fields={fields.slice(0, 9)} data={data} />
        </fieldset>
        <fieldset>
          <legend>Weather coordinates</legend>
          <Fields fields={fields.slice(9, 11)} data={data} />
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
