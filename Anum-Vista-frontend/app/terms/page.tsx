import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Terms of service — Anum Vista",
  description:
    "Terms for the Anum Vista website, the staff apartment portal, and WhatsApp building notices from Anum Vista Welfare Association.",
};

const LAST_UPDATED = "9 December 2026";

const ADDRESS = "ROOM NO 1 , 3RD FLOOR PLOT NO D-2, ANUM VISTA, BLOCK -L NORTH NAZIMABAD, Karachi Central North Nazimabad Town";
const PHONE_DISPLAY = "+92 322 3502909";
const PHONE_TEL = "+923223502909";
const PRIVACY_EMAIL = "privacy@anumvista.com";

const sections = [
  { href: "#who", label: "Who these terms cover" },
  { href: "#website", label: "The website" },
  { href: "#portal", label: "The staff portal" },
  { href: "#whatsapp", label: "WhatsApp messages" },
  { href: "#privacy", label: "Privacy" },
  { href: "#changes", label: "Changes" },
  { href: "#contact", label: "Contact" },
];

export default function TermsPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-6 py-4">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-black text-xs font-bold text-white">
              AV
            </div>
            <div>
              <p className="text-sm font-bold uppercase tracking-tight">Anum Vista</p>
              <p className="text-xs font-medium text-slate-500">Apartment management</p>
            </div>
          </Link>
          <Link
            href="/login"
            className="rounded-lg bg-black px-4 py-2 text-sm font-semibold text-white press-feedback"
          >
            Sign in
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-3xl flex-1 px-6 py-12 sm:py-16">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
          Anum Vista Welfare Association
        </p>
        <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
          Terms of service
        </h1>
        <p className="mt-4 text-base leading-7 text-slate-700">
          These terms describe how Anum Vista Welfare Association offers this website, the staff portal for the Anum Vista building in North Nazimabad, Karachi, and WhatsApp notices about building matters. They are based on what the software does today.
        </p>
        <p className="mt-3 text-sm font-medium text-slate-600">Last updated: {LAST_UPDATED}</p>
        <p className="mt-3 text-sm leading-6 text-slate-600">
          You can read this page without signing in. Personal data is described in the{" "}
          <Link href="/privacy" className="font-semibold text-slate-950 underline underline-offset-4">
            privacy policy
          </Link>
          .
        </p>

        <nav aria-label="On this page" className="mt-8 rounded-2xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">On this page</p>
          <ol className="mt-3 grid gap-2 sm:grid-cols-2">
            {sections.map((section) => (
              <li key={section.href}>
                <a href={section.href} className="text-sm font-medium text-slate-800 underline-offset-4 hover:underline">
                  {section.label}
                </a>
              </li>
            ))}
          </ol>
        </nav>

        <section id="who" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Who these terms cover</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            These terms apply to anyone who reads this website, anyone the association gives a staff login, and anyone who receives a WhatsApp message sent from the portal.
          </p>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The association runs the website and the portal for its own building. There is no public registration, and residents do not get a login.
          </p>
        </section>

        <section id="website" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">The website</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The public pages are this site’s home page, this terms page, and the privacy policy. They can be read without an account. They do not take payments and they do not collect a name or phone number from visitors.
          </p>
        </section>

        <section id="portal" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">The staff portal</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The portal is for association staff. It is used to keep the flat directory, record maintenance dues, receipts, and expenses, and send building notices. A staff account is issued by the association. The role on that account limits which pages that person can open.
          </p>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>Use the account only for the association’s building work.</li>
            <li>Keep the username and password to yourself. The association can turn an account off.</li>
            <li>Enter resident and payment details that belong to the building records. A signed-in session lasts 24 hours.</li>
            <li>Only the admin can open the database and its backups. Records are kept for 1 week.</li>
          </ul>
        </section>

        <section id="whatsapp" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">WhatsApp messages</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            WhatsApp sending is not switched on yet. When it is, the portal sends building notices, such as maintenance-due reminders, through Meta’s WhatsApp Cloud API. The association’s name for these messages is Anum Vista Welfare Association. Reminder text is signed “Anum Vista Management”.
          </p>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>
              A message is sent only after the person has agreed, in these words: “I agree to receive WhatsApp messages from Anum Vista Welfare Association about building matters, such as maintenance dues, on this number.”
            </li>
            <li>The portal sends only to the phone number stored on that resident’s record, and it refuses the send if the status is not agreed.</li>
            <li>Messages are about building matters. They are not a general chat service, and the portal does not read replies. A reply such as “STOP” is not processed automatically.</li>
            <li>
              To opt out, email{" "}
              <a href={`mailto:${PRIVACY_EMAIL}`} className="font-medium text-slate-950 underline underline-offset-4">
                {PRIVACY_EMAIL}
              </a>
              , call{" "}
              <a href={`tel:${PHONE_TEL}`} className="font-medium text-slate-950 underline underline-offset-4">
                {PHONE_DISPLAY}
              </a>
              , or write to the address below. The association marks the number within 3 to 5 business days. You can also block the association’s WhatsApp number in the WhatsApp app.
            </li>
          </ul>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Meta processes the phone number and message text in order to deliver the message. Delivery is covered by the{" "}
            <a href="https://www.whatsapp.com/legal/business-policy/" className="font-medium text-slate-950 underline underline-offset-4">
              WhatsApp Business Policy
            </a>
            .
          </p>
        </section>

        <section id="privacy" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Privacy</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            What the association stores, who can see it, and how to ask for a correction or deletion are in the{" "}
            <Link href="/privacy" className="font-medium text-slate-950 underline underline-offset-4">
              privacy policy
            </Link>
            . Deletion steps are in{" "}
            <Link href="/privacy#data-deletion" className="font-medium text-slate-950 underline underline-offset-4">
              Request data deletion
            </Link>
            .
          </p>
        </section>

        <section id="changes" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Changes</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The association may update these terms by publishing a new version on this page. The date at the top is the date of the current version.
          </p>
        </section>

        <section id="contact" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Contact</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Questions about these terms go to:
          </p>
          <div className="mt-4 rounded-2xl border border-slate-200 bg-white p-5">
            <p className="text-sm font-semibold tracking-wide text-slate-950">ANUM VISTA WELFARE ASSOCIATION</p>
            <address className="mt-3 text-base not-italic leading-7 text-slate-700">
              {ADDRESS}
            </address>
            <p className="mt-3 text-base text-slate-700">
              Email:{" "}
              <a href={`mailto:${PRIVACY_EMAIL}`} className="font-semibold text-slate-950 underline underline-offset-4">
                {PRIVACY_EMAIL}
              </a>
            </p>
            <p className="mt-3 text-base text-slate-700">
              Phone:{" "}
              <a href={`tel:${PHONE_TEL}`} className="font-semibold text-slate-950 underline underline-offset-4">
                {PHONE_DISPLAY}
              </a>
            </p>
            <p className="mt-3 text-sm text-slate-600">Last updated: {LAST_UPDATED}</p>
          </div>
        </section>
      </main>

      <footer className="bg-slate-950 text-slate-300">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-6 py-8 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-semibold text-white">Anum Vista Welfare Association</p>
            <p className="mt-1 text-sm text-slate-400">North Nazimabad, Karachi</p>
          </div>
          <div className="flex flex-col gap-2 text-sm sm:items-end">
            <Link href="/privacy" className="font-semibold text-white underline-offset-4 hover:underline">
              Privacy policy
            </Link>
            <Link href="/" className="text-slate-400 underline-offset-4 hover:text-white hover:underline">
              Back to the website
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
