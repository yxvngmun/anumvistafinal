import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Privacy policy — Anum Vista",
  description:
    "How Anum Vista Welfare Association collects, uses, and stores personal data, including WhatsApp phone numbers and messages processed by Meta, and how to request deletion.",
};

const LAST_UPDATED = "9 December 2026";

const ADDRESS = "ROOM NO 1 , 3RD FLOOR PLOT NO D-2, ANUM VISTA, BLOCK -L NORTH NAZIMABAD, Karachi Central North Nazimabad Town";
const PHONE_DISPLAY = "+92 322 3502909";
const PHONE_TEL = "+923223502909";

function Todo({ children }: { children: ReactNode }) {
  return (
    <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-950">
      <span className="font-semibold">TODO: </span>
      {children}
    </p>
  );
}

const sections = [
  { href: "#data-we-collect", label: "Data we collect" },
  { href: "#how-we-use-it", label: "How we use it" },
  { href: "#whatsapp", label: "WhatsApp and Meta" },
  { href: "#consent", label: "Consent and opting out" },
  { href: "#third-parties", label: "Third parties" },
  { href: "#storage", label: "Storage, security, and retention" },
  { href: "#your-rights", label: "Your rights" },
  { href: "#data-deletion", label: "Request data deletion" },
  { href: "#cookies", label: "Cookies" },
  { href: "#contact", label: "Contact" },
];

export default function PrivacyPage() {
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
          Privacy policy
        </h1>
        <p className="mt-4 text-base leading-7 text-slate-700">
          This policy describes how Anum Vista Welfare Association handles personal data in this website and in the apartment finance portal used for the Anum Vista building in North Nazimabad, Karachi. It is based on what the software does today. Where a practice is not built or not decided, it is marked TODO.
        </p>
        <p className="mt-3 text-sm font-medium text-slate-600">Last updated: {LAST_UPDATED}</p>
        <p className="mt-3 text-sm leading-6 text-slate-600">
          You can read this page without signing in. To ask us to delete data, use the steps in{" "}
          <a href="#data-deletion" className="font-semibold text-slate-950 underline underline-offset-4">
            Request data deletion
          </a>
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

        <section id="data-we-collect" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Data we collect</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            There is no public registration form. Association staff enter records into the portal after they sign in. Visitors who only read this website are not asked for a name, phone number, or account.
          </p>

          <h3 className="mt-6 text-base font-semibold text-slate-950">Residents, owners, and tenants</h3>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>Flat or shop number, and whether the unit is residential or a shop.</li>
            <li>Owner name and owner phone number, when staff record them.</li>
            <li>Resident name, phone number, and CNIC (national identity number).</li>
            <li>Whether the flat is occupied or vacant, and whether it is rented.</li>
            <li>If it is rented: tenant name, tenant phone number, and tenant CNIC.</li>
            <li>Monthly maintenance fee, number of cars, and any extra car fee.</li>
            <li>Last month treated as paid, and any partial amount paid toward a later month.</li>
          </ul>

          <h3 className="mt-6 text-base font-semibold text-slate-950">Payments and building money</h3>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>Receipt number, date, amount, and whether the entry is money in, money out, or a transfer.</li>
            <li>Category, such as maintenance, an expense, advertisement income, or other.</li>
            <li>Payment mode as a label: cash, bank transfer, cheque, online, or other. The portal has no field for a card number or bank account number.</li>
            <li>Which treasurer the cash is credited to or paid from. Those treasurer names are stored.</li>
            <li>Notes and expense descriptions. Staff can type anything here, so a note may contain personal details if someone writes them in.</li>
            <li>Who submitted, approved, rejected, cancelled, or restored an entry, and the reason when one is recorded.</li>
            <li>Advertiser name and annual fee, when staff record advertisement income.</li>
            <li>Names and amounts for other building income staff record, and monthly snapshots of funds and outstanding maintenance.</li>
          </ul>

          <h3 className="mt-6 text-base font-semibold text-slate-950">Staff accounts</h3>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>Username, role, whether the account is active, and when it was created.</li>
            <li>Email address, if one was saved. Email is optional in the database.</li>
            <li>Password, stored as a bcrypt hash.</li>
            <li>In-app notifications for that staff user.</li>
            <li>An audit log of staff actions, including sign-in, resident edits, and transaction decisions. The log stores the username and a short JSON note of what changed.</li>
          </ul>
          <Todo>
            A public contact email for the association is not recorded in this project. The published contact methods are the phone number and postal address below.
          </Todo>
        </section>

        <section id="how-we-use-it" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Why we collect it and how we use it</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The association uses these records to run the building: keep a directory of flats, work out maintenance dues, record receipts and expenses, track cash held by treasurers, and limit which staff can see or change each part of the portal.
          </p>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>Phone numbers are used to contact the person for that flat, including WhatsApp reminders about unpaid maintenance.</li>
            <li>CNIC numbers are stored so staff can identify the owner or tenant connected to a flat.</li>
            <li>Payment history is used to show what is paid, what is overdue, and the treasury position.</li>
            <li>Staff usernames, password hashes, and roles are used to sign people in and to apply their permissions.</li>
            <li>The audit log is used so senior staff can see who changed a record.</li>
          </ul>
          <p className="mt-3 text-base leading-7 text-slate-700">
            A maintenance reminder composed by the portal names the resident, the flat, the amount due, the number of overdue months, and the unpaid months, and it is signed “Anum Vista Management”. A signed-in staff member can also submit a different message body through the same WhatsApp send action.
          </p>
        </section>

        <section id="whatsapp" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">WhatsApp data and Meta</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            WhatsApp sending is not switched on yet. When it is, the portal will send messages through Meta’s WhatsApp Cloud API at graph.facebook.com. Meta Platforms, Inc. processes that information to deliver the message and to operate WhatsApp.
          </p>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>
              <span className="font-semibold text-slate-950">Phone numbers.</span> The recipient number is the contact saved on the resident record. Before the call to Meta, the software strips spaces, plus signs, and dashes from that number.
            </li>
            <li>
              <span className="font-semibold text-slate-950">Message content.</span> The text of the message is sent to Meta in the API request. For a dues reminder, that text includes the resident’s name, flat number, amount due, and unpaid months.
            </li>
            <li>
              <span className="font-semibold text-slate-950">Delivery status.</span> If Meta accepts the message, the API response includes a message identifier. If Meta rejects it, the response includes an error. The portal shows that result to the staff member in the browser as sending, sent, or error. Meta also processes later delivery status on Meta’s systems, such as sent, delivered, read, or failed.
            </li>
          </ul>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Our database does not store the message text, the message identifier, or delivery status. Those values exist in the send request, in Meta’s response, and in the staff member’s browser until they leave the page. The portal does not subscribe to WhatsApp webhooks, so it does not receive or store later delivery or read receipts from Meta.
          </p>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Meta’s own privacy notices describe how Meta handles WhatsApp data:{" "}
            <a href="https://www.whatsapp.com/legal/privacy-policy" className="font-medium text-slate-950 underline underline-offset-4">
              WhatsApp Privacy Policy
            </a>{" "}
            and{" "}
            <a href="https://www.facebook.com/privacy/policy/" className="font-medium text-slate-950 underline underline-offset-4">
              Meta Privacy Policy
            </a>
            . Business-initiated WhatsApp messages are also covered by the{" "}
            <a href="https://www.whatsapp.com/legal/business-policy/" className="font-medium text-slate-950 underline underline-offset-4">
              WhatsApp Business Policy
            </a>
            .
          </p>
        </section>

        <section id="consent" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Consent to receive messages, and how to opt out</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            WhatsApp messages from this portal are building notices, including maintenance-due reminders, sent by association staff to a phone number on a resident record. The association’s name for these messages is Anum Vista Welfare Association. The reminder text is signed “Anum Vista Management”.
          </p>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Each resident record stores a WhatsApp status for the phone number on that record: not asked, agreed, or opted out. When staff save a status, the portal stores the date of that change. Staff set Agreed only after the person agrees to this wording: “I agree to receive WhatsApp messages from Anum Vista Welfare Association about building matters, such as maintenance dues, on this number.”
          </p>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The portal refuses to send a WhatsApp message unless the status is agreed, and it sends only to the phone number stored on that resident record. If staff change the phone number and do not set the status again in the same save, the status returns to not asked.
          </p>
          <h3 className="mt-6 text-base font-semibold text-slate-950">How to opt out</h3>
          <ol className="mt-3 list-decimal space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>
              Call{" "}
              <a href={`tel:${PHONE_TEL}`} className="font-medium text-slate-950 underline underline-offset-4">
                {PHONE_DISPLAY}
              </a>{" "}
              or write to the address in the contact section. You do not need a portal login.
            </li>
            <li>Say that you do not want WhatsApp messages from Anum Vista Welfare Association.</li>
            <li>Give the phone number that should stop receiving messages, and your name and flat number if you have them.</li>
          </ol>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Staff record the opt-out by setting that resident’s WhatsApp status to opted out. The portal then refuses further WhatsApp sends to that number. You can also block the association’s WhatsApp number in the WhatsApp app. Blocking is handled by WhatsApp.
          </p>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The portal does not read WhatsApp replies. A message such as “STOP” is not processed automatically. Opt out by phone or post so staff can mark the number.
          </p>
          <Todo>
            No response time for opt-out requests is published. Requests are handled manually.
          </Todo>
        </section>

        <section id="third-parties" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Third parties we share data with</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Personal data is available to association staff according to their role in the portal. Outside the association, the software is built to share data only with the services below, and only for the reason given.
          </p>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>
              <span className="font-semibold text-slate-950">Meta Platforms, Inc. (WhatsApp).</span> When sending is switched on, the recipient phone number and message content go to Meta’s WhatsApp Cloud API so Meta can deliver the message and process delivery status. Sending is not switched on yet, so Meta is not receiving messages from this portal today.
            </li>
            <li>
              <span className="font-semibold text-slate-950">Turso (libSQL).</span> The deployment file points the production database at Turso in AWS us-east-1. Resident, payment, staff, and audit records are stored there when those settings are present.
            </li>
            <li>
              <span className="font-semibold text-slate-950">Render.</span> The deployment file hosts the API on Render in Oregon. API requests, including personal data staff send, pass through that host on the way to the database.
            </li>
          </ul>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The public website at www.anumvista.com is served by Vercel. On 9 December 2026 the homepage response named Vercel as the server and did not set a cookie. What Vercel records about visitors is described in the{" "}
            <a href="https://vercel.com/legal/privacy-policy" className="font-medium text-slate-950 underline underline-offset-4">
              Vercel Privacy Policy
            </a>
            .
          </p>
          <Todo>
            This page does not list a lawyer, accountant, bank, or government body as a recipient. If the association later shares records with one of them, this page needs to say so. Nothing in the software sells personal data or sends it to an advertising network.
          </Todo>
        </section>

        <section id="storage" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Storage, security, and retention</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Resident, payment, staff, and audit records are stored in the application database. With the production settings in the deployment file, that database is Turso. If those settings are absent, the API uses a SQLite file on the machine that runs it. The Turso connection is opened over HTTPS.
          </p>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>Staff passwords are stored as bcrypt hashes.</li>
            <li>A signed-in session is a JSON Web Token that expires 24 hours after it is issued. The browser keeps it in localStorage. Signing out removes it from that browser.</li>
            <li>Portal pages that show resident and finance records require a valid staff token. This privacy page does not.</li>
            <li>WhatsApp message text and delivery status are not written into our database.</li>
          </ul>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Records stay in the database until a staff member deletes or edits them, or until the association completes a deletion request. The software has no automatic retention period and no scheduled purge.
          </p>
          <Todo>
            How long payment records, CNIC numbers, and audit logs are kept after someone moves out is not decided. Backups, who can open the database, and encryption of data at rest are not described in this project. This page does not claim a security certification.
          </Todo>
        </section>

        <section id="your-rights" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Your rights</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            You can ask the association, without signing in to the portal:
          </p>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>What personal data we hold about you.</li>
            <li>To correct a name, phone number, CNIC, or other detail that is wrong.</li>
            <li>To delete your data, using the steps in the next section.</li>
            <li>To stop WhatsApp messages, using the opt-out steps above.</li>
          </ul>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Call {PHONE_DISPLAY} or write to the postal address in the contact section. Tell us your name, flat number if you have one, and the phone number on the record so we can find it. If you are a staff user, include your username.
          </p>
          <p className="mt-3 text-base leading-7 text-slate-700">
            There is no form or button on this website for these requests. They are handled manually by the association. This page does not claim compliance with a particular privacy statute.
          </p>
          <Todo>
            No number of days is published for how long the association takes to answer an access, correction, opt-out, or deletion request.
          </Todo>
        </section>

        <section id="data-deletion" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Request data deletion</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            You can ask Anum Vista Welfare Association to delete personal data held in this portal. You do not need an account, and you do not need to sign in. The association does not use Facebook Login, so there is no Meta user id on your record. Send the request to us directly.
          </p>
          <ol className="mt-3 list-decimal space-y-2 pl-5 text-base leading-7 text-slate-700">
            <li>
              Contact us by phone at{" "}
              <a href={`tel:${PHONE_TEL}`} className="font-medium text-slate-950 underline underline-offset-4">
                {PHONE_DISPLAY}
              </a>{" "}
              or by post at the address in the contact section.
            </li>
            <li>Say that you are requesting deletion of your personal data.</li>
            <li>Include your name, your flat number if you have one, and the phone number saved on the record. A staff user should include their username.</li>
            <li>Say what should be deleted: resident or tenant details (name, phone, CNIC), use of your number for WhatsApp, a staff login, or all of these.</li>
            <li>If you are writing, you may address the request to Anum Vista Welfare Association.</li>
          </ol>
          <p className="mt-3 text-base leading-7 text-slate-700">
            We will look up the matching record and delete the personal data you asked us to remove from the portal. We will tell you what was deleted. The portal does not keep a copy of WhatsApp message text. Phone numbers and message content already sent to Meta were processed by Meta to deliver those messages. We cannot delete Meta’s copies. Meta’s privacy policy, linked above, describes Meta’s own handling of that information.
          </p>
          <Todo>
            There is no email address on this website for deletion requests. Phone and post are the methods available here.
          </Todo>
          <Todo>
            No completion time is published. Deletion is manual. It is also not decided which payment or audit records the association will keep after a deletion request. If something is kept, we will tell you what was kept and the reason we still have.
          </Todo>
        </section>

        <section id="cookies" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Cookies</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            The application code does not set cookies. It does not use an advertising or analytics cookie.
          </p>
          <p className="mt-3 text-base leading-7 text-slate-700">
            On a staff browser, the portal stores three values in localStorage: the sign-in token (<span className="font-mono text-sm">av_token</span>), the role (<span className="font-mono text-sm">av_role</span>), and the light or dark theme (<span className="font-mono text-sm">av_theme</span>). LocalStorage stays on that device until the browser clears it. Signing out removes the token and the role. The public pages do not require these values.
          </p>
          <p className="mt-3 text-base leading-7 text-slate-700">
            On 9 December 2026, a request for the public homepage did not include a Set-Cookie header from Vercel.
          </p>
        </section>

        <section id="contact" className="mt-12 scroll-mt-8">
          <h2 className="text-xl font-semibold tracking-tight text-slate-950">Contact</h2>
          <p className="mt-3 text-base leading-7 text-slate-700">
            Questions about this policy, a correction, an opt-out, or a deletion request go to:
          </p>
          <div className="mt-4 rounded-2xl border border-slate-200 bg-white p-5">
            <p className="text-sm font-semibold tracking-wide text-slate-950">ANUM VISTA WELFARE ASSOCIATION</p>
            <address className="mt-3 text-base not-italic leading-7 text-slate-700">
              {ADDRESS}
            </address>
            <p className="mt-3 text-base text-slate-700">
              Phone:{" "}
              <a href={`tel:${PHONE_TEL}`} className="font-semibold text-slate-950 underline underline-offset-4">
                {PHONE_DISPLAY}
              </a>
            </p>
            <p className="mt-3 text-sm text-slate-600">Last updated: {LAST_UPDATED}</p>
          </div>
          <Todo>Add a monitored email address for privacy and data-deletion requests when the association has one.</Todo>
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
