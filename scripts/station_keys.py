"""Enter optional provider credentials directly into Windows, never in the browser UI."""

import json
from tkinter import Tk, StringVar, ttk, messagebox
import win32crypt
from backend.air import KEY_FILE, OPENAQ, GOV, get


def verify_and_save(provider, token):
    if provider == "OPENAQ":
        payload = get(
            OPENAQ + "/locations",
            headers={"X-API-Key": token},
            params={"limit": 1},
        )
        if not isinstance(payload.get("results"), list):
            raise ValueError()
    else:
        payload = get(GOV, params={"api-key": token, "format": "json", "limit": 1})
        if not isinstance(payload.get("records"), list):
            raise ValueError()
    saved = {}
    if KEY_FILE.exists():
        saved = json.loads(
            win32crypt.CryptUnprotectData(KEY_FILE.read_bytes(), None, None, None, 1)[1]
        )
    saved[provider] = token
    KEY_FILE.parent.mkdir(exist_ok=True)
    tmp = KEY_FILE.with_suffix(".pending")
    tmp.write_bytes(
        win32crypt.CryptProtectData(
            json.dumps(saved).encode(),
            "FasalRakshak station keys",
            None,
            None,
            None,
            1,
        )
    )
    tmp.replace(KEY_FILE)


def main():
    root = Tk()
    root.title("FasalRakshak | Air monitoring stations")
    box = ttk.Frame(root, padding=22)
    box.pack()
    ttk.Label(
        box,
        text="Paste one or both API keys. Blank fields keep existing keys.\nKeys are verified with the issuing provider and encrypted for this Windows account.",
    ).pack(anchor="w")
    fields = {}
    for provider, label in [("OPENAQ", "OpenAQ"), ("DATAGOVIN", "data.gov.in (CPCB)")]:
        ttk.Label(box, text=label, padding=(0, 15, 0, 4)).pack(anchor="w")
        fields[provider] = StringVar()
        ttk.Entry(box, textvariable=fields[provider], show="*", width=58).pack(fill="x")

    def save():
        success = []
        errors = []
        for provider, field in fields.items():
            token = field.get().strip()
            if not token:
                continue
            try:
                verify_and_save(provider, token)
            except Exception:
                errors.append(provider)
                continue
            success.append(provider)
            field.set("")
        if success:
            messagebox.showinfo(
                "Connected",
                "Verified and saved: "
                + ", ".join(success)
                + ". Refresh weather in FasalRakshak.",
            )
        if errors:
            messagebox.showwarning(
                "Check connection",
                "Unable to verify: "
                + ", ".join(errors)
                + ". Check your key or try again later.",
            )
        elif success:
            root.destroy()
        else:
            messagebox.showinfo(
                "Enter an API key",
                "Enter at least one key, or close this window to use Open-Meteo.",
            )

    ttk.Button(box, text="Verify and save", command=save).pack(pady=(18, 0))
    root.mainloop()


if __name__ == "__main__":
    main()
