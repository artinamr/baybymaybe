"use client";

import { useEffect, useId, useRef, useState, useSyncExternalStore, type FormEvent, type ReactNode } from "react";
import { CONTACT, FORM_ENDPOINT, PAGES } from "@/lib/content";
import { onYours, setSite, yours } from "@/lib/yours";

const NEEDS = ["Website", "Platform", "AI automation", "Not sure yet"] as const;
type State = "idle" | "sending" | "sent" | "error";
type Kind = "audit" | "project";

/** What each kind of message asks for and says. `done` names the address the reply goes to. */
const COPY: Record<
  Kind,
  { tab: string; subject: string; send: string; note: string; done: (to: ReactNode) => ReactNode; msgLabel: string; msgHint: string; msgPlaceholder: string }
> = {
  audit: {
    tab: "A free website audit",
    subject: "Free audit",
    send: "Start my free audit",
    note: "Free, and no pitch. We reply within two days.",
    done: (to) => <>It’s with us. You’ll have your audit, a straight answer with no pitch, within two days at {to}.</>,
    msgLabel: "Anything we should know?",
    msgHint: "(optional)",
    msgPlaceholder: "What’s working, what isn’t, what you’d like it to do.",
  },
  project: {
    tab: "A new project",
    subject: "New project",
    send: "Send my enquiry",
    note: "We reply within two days, with the next step.",
    done: (to) => <>It’s with us. We’ll reply within two days, at {to}, with what we’d suggest as the next step.</>,
    msgLabel: "Tell us about the project",
    msgHint: "",
    msgPlaceholder: "What you need, who it’s for, and any dates that matter.",
  },
};

/** What a field says when it can't be sent as it is. */
const MSG = {
  name: "Your name, so we know who to write to.",
  emailEmpty: "Your email, so we can reply to you.",
  emailBad: "Check the address: it needs an @ and an ending, like you@yourbusiness.com.",
  message: "A line or two about the project, so we can reply properly.",
};
const emailError = (v: string) => (!v ? MSG.emailEmpty : /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v) ? undefined : MSG.emailBad);

/** A plain email with everything the form holds: the way through if the post fails. */
function mailto(f: { kind: Kind; name: string; email: string; site: string; need: string; message: string }) {
  const subject = encodeURIComponent(`${COPY[f.kind].subject}${f.site ? `: ${f.site}` : ""}`);
  const body = encodeURIComponent(
    `Name: ${f.name}\nEmail: ${f.email}\nWebsite: ${f.site || "not given"}\nWhat we need: ${f.need}\n\n${f.message}`.trim() + "\n"
  );
  return `mailto:${CONTACT.email}?subject=${subject}&body=${body}`;
}

/**
 * THE FORM — the site's one ask. Name, email, the website, what you need,
 * anything else. As an audit (the footer's) the message is optional; as a
 * project enquiry it is the point, so it is required. `intent="choose"` (the
 * contact page) lets the reader pick. It posts to FORM_ENDPOINT
 * (lib/content.ts) and says plainly what happened; if the post cannot go
 * through, it hands you the same message as an email, already written.
 *
 * Focus never drops to the page: after a failed send it returns to the send
 * button, after a sent one it moves to the thank-you, and "Send another"
 * brings it back to the first field (name and email kept).
 */
export function AuditForm({ tone = "paper", intent = "audit" }: { tone?: "paper" | "card"; intent?: Kind | "choose" }) {
  const uid = useId();
  const [kind, setKind] = useState<Kind>(intent === "project" ? "project" : "audit");
  const copyFor = COPY[kind];
  const [need, setNeed] = useState<string[]>([]);
  const [state, setState] = useState<State>("idle");
  const [errs, setErrs] = useState<{ name?: string; email?: string; message?: string }>({});
  const [sentTo, setSentTo] = useState("");
  const [sentAddr, setSentAddr] = useState("");
  // What "Send another" fills back in: the same person, a new message.
  const [kept, setKept] = useState({ name: "", email: "" });
  const [mailHref, setMailHref] = useState(`mailto:${CONTACT.email}`);
  // The website: the same address as the one typed beside "Let's talk." on the home page.
  const site = useSyncExternalStore(
    onYours,
    () => yours.site,
    () => ""
  );
  // The thank-you keeps the form's height, so the page never jumps under the reader.
  const formRef = useRef<HTMLFormElement>(null);
  const [doneH, setDoneH] = useState(0);
  const sendRef = useRef<HTMLButtonElement>(null);
  const doneRef = useRef<HTMLParagraphElement>(null);
  const nameRef = useRef<HTMLInputElement>(null);

  // Where focus goes when the state changes (the send button is disabled while
  // sending, which drops focus to the page; nothing here runs on first load).
  const was = useRef<State>(state);
  useEffect(() => {
    const prev = was.current;
    was.current = state;
    if (state === "sent") doneRef.current?.focus();
    else if (state === "error" && prev === "sending") sendRef.current?.focus();
    else if (state === "idle" && prev === "sent") nameRef.current?.focus();
  }, [state]);

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (state === "sending") return;
    const data = new FormData(e.currentTarget);
    const name = String(data.get("name") ?? "").trim();
    const email = String(data.get("email") ?? "").trim();
    const site = String(data.get("site") ?? "").trim();
    const message = String(data.get("message") ?? "").trim();
    const honey = String(data.get("_honey") ?? "");
    const bad: typeof errs = {};
    if (!name) bad.name = MSG.name;
    const emailBad = emailError(email);
    if (emailBad) bad.email = emailBad;
    if (kind === "project" && message.length < 10) bad.message = MSG.message;
    setErrs(bad);
    if (bad.name || bad.email || bad.message) {
      const first = bad.name ? "input[name=name]" : bad.email ? "input[name=email]" : "textarea[name=message]";
      e.currentTarget.querySelector<HTMLElement>(first)?.focus();
      return;
    }
    const needs = need.length ? need.join(", ") : "Not said";
    setMailHref(mailto({ kind, name, email, site, need: needs, message }));
    setKept({ name, email });
    // A bot filled the hidden field: thank it and send nothing.
    if (honey) {
      setDoneH(formRef.current?.offsetHeight ?? 0);
      setSentTo(name);
      setSentAddr(email);
      setState("sent");
      return;
    }
    setState("sending");
    const ctl = new AbortController();
    const timer = window.setTimeout(() => ctl.abort(), 15000);
    try {
      const r = await fetch(FORM_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          name,
          email,
          website: site || "Not given",
          need: needs,
          message: message || "No message",
          _subject: `${copyFor.subject}: ${site || name}`,
          _replyto: email,
          _template: "table",
          _captcha: "false",
        }),
        signal: ctl.signal,
      });
      const j = (await r.json().catch(() => ({}))) as { success?: boolean | string; ok?: boolean };
      const ok = r.ok && (j.success === undefined ? j.ok !== false : j.success === true || j.success === "true");
      setDoneH(formRef.current?.offsetHeight ?? 0);
      setSentTo(name);
      setSentAddr(email);
      setState(ok ? "sent" : "error");
    } catch {
      setState("error");
    } finally {
      window.clearTimeout(timer);
    }
  };

  if (state === "sent") {
    return (
      <div className={`audit-form af-${tone} af-done`} role="status" aria-live="polite" style={doneH ? { minHeight: doneH } : undefined}>
        <span className="af-tick" aria-hidden>
          <svg viewBox="0 0 24 24">
            <path d="M5 12.5l4.4 4.3L19 7.5" />
          </svg>
        </span>
        <p className="af-done-title" ref={doneRef} tabIndex={-1}>
          Thank you{sentTo ? `, ${sentTo.split(" ")[0]}` : ""}.
        </p>
        <p className="af-done-line">{copyFor.done(sentAddr ? <strong>{sentAddr}</strong> : "the address you gave")}</p>
        <p className="af-note">
          Nothing by then? Check your spam folder, or write to{" "}
          <a className="af-mail" href={`mailto:${CONTACT.email}`}>
            {CONTACT.email}
          </a>
          .
        </p>
        <button
          type="button"
          className="text-link"
          onClick={() => {
            setState("idle");
            setNeed([]);
            setErrs({});
          }}
        >
          Send another <span aria-hidden>↺</span>
        </button>
      </div>
    );
  }

  return (
    <form ref={formRef} className={`audit-form af-${tone}`} onSubmit={submit} noValidate data-state={state}>
      {intent === "choose" ? (
        <div className="af-kind" role="group" aria-label="What would you like?">
          {(["audit", "project"] as const).map((k) => (
            <button
              key={k}
              type="button"
              aria-pressed={kind === k}
              className="af-kind-opt"
              onClick={() => {
                setKind(k);
                setErrs((x) => ({ ...x, message: undefined }));
              }}
            >
              {COPY[k].tab}
            </button>
          ))}
        </div>
      ) : null}
      <fieldset className="af-need">
        <legend className="af-label">What do you need?</legend>
        <div className="af-chips">
          {NEEDS.map((n) => {
            const on = need.includes(n);
            return (
              <button
                key={n}
                type="button"
                className="chip"
                aria-pressed={on}
                onClick={() => setNeed((cur) => (on ? cur.filter((x) => x !== n) : [...cur, n]))}
              >
                {n}
              </button>
            );
          })}
        </div>
      </fieldset>
      <div className="af-grid">
        <label className="af-field" data-bad={errs.name ? "" : undefined}>
          <span className="af-label">Your name</span>
          <input
            ref={nameRef}
            name="name"
            autoComplete="name"
            autoCapitalize="words"
            placeholder="Full name"
            defaultValue={kept.name || undefined}
            aria-required="true"
            aria-invalid={errs.name ? true : undefined}
            aria-describedby={errs.name ? `${uid}-n` : undefined}
            onInput={() => errs.name && setErrs((x) => ({ ...x, name: undefined }))}
          />
          {errs.name ? (
            <span className="af-err" id={`${uid}-n`}>
              {errs.name}
            </span>
          ) : null}
        </label>
        <label className="af-field" data-bad={errs.email ? "" : undefined}>
          <span className="af-label">Your email</span>
          <input
            name="email"
            type="email"
            inputMode="email"
            autoComplete="email"
            autoCapitalize="none"
            spellCheck={false}
            placeholder="you@yourbusiness.com"
            defaultValue={kept.email || undefined}
            aria-required="true"
            aria-invalid={errs.email ? true : undefined}
            aria-describedby={errs.email ? `${uid}-e` : undefined}
            // Typing clears "missing" at once; "incomplete" stays until the address is whole.
            onInput={(e) => {
              if (errs.email && (errs.email === MSG.emailEmpty || !emailError(e.currentTarget.value.trim())))
                setErrs((x) => ({ ...x, email: undefined }));
            }}
            // Moving on to another field with half an address says so then, not only on send. Only
            // for a field: the line it adds moves everything below it, and a click on the send
            // button (or a link) would land on the gap instead.
            onBlur={(e) => {
              const v = e.currentTarget.value.trim();
              const next = e.relatedTarget;
              if (v && emailError(v) && next instanceof HTMLElement && next.matches("input, textarea") && e.currentTarget.form?.contains(next))
                setErrs((x) => ({ ...x, email: MSG.emailBad }));
            }}
          />
          {errs.email ? (
            <span className="af-err" id={`${uid}-e`}>
              {errs.email}
            </span>
          ) : null}
        </label>
        <label className="af-field af-wide">
          <span className="af-label">
            Your website <span className="af-opt">(if you have one)</span>
          </span>
          <input name="site" value={site} onChange={(e) => setSite(e.currentTarget.value)} inputMode="url" autoComplete="url" autoCapitalize="none" autoCorrect="off" spellCheck={false} placeholder="yourbusiness.com" />
        </label>
        <label className="af-field af-wide" data-bad={errs.message ? "" : undefined}>
          <span className="af-label">
            {copyFor.msgLabel} {copyFor.msgHint ? <span className="af-opt">{copyFor.msgHint}</span> : null}
          </span>
          <textarea
            name="message"
            rows={kind === "project" ? 4 : 3}
            placeholder={copyFor.msgPlaceholder}
            aria-required={kind === "project" ? true : undefined}
            aria-invalid={errs.message ? true : undefined}
            aria-describedby={errs.message ? `${uid}-m` : undefined}
            onInput={() => errs.message && setErrs((x) => ({ ...x, message: undefined }))}
          />
          {errs.message ? (
            <span className="af-err" id={`${uid}-m`}>
              {errs.message}
            </span>
          ) : null}
        </label>
        {/* A field only bots fill. */}
        <label className="af-honey" aria-hidden>
          Leave this empty
          <input name="_honey" tabIndex={-1} autoComplete="off" />
        </label>
      </div>
      <div className="af-foot">
        <button ref={sendRef} type="submit" className="pill btn-shine pill-lg af-send" disabled={state === "sending"}>
          <span>{state === "sending" ? "Sending…" : copyFor.send}</span>
          <span className="pill-arrow" aria-hidden>
            <span>→</span>
            <span>→</span>
          </span>
        </button>
        <p className="af-note" aria-live="polite">
          {state === "error" ? (
            <>
              That didn’t go through. Try again in a moment, or{" "}
              <a href={mailHref} className="af-mail">
                send it as an email instead
              </a>
              . It’s already written.
            </>
          ) : (
            <>{copyFor.note}</>
          )}
        </p>
      </div>
      <p className="af-privacy">
        We use your details only to reply to you, and never add you to a mailing list.{" "}
        <a href={PAGES.privacy}>Privacy policy</a>
      </p>
    </form>
  );
}
