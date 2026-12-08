import Link from "next/link";

const points = [
  {
    title: "Resident directory",
    body: "Keep owners, tenants, and unit status in one place for every flat in the building.",
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth={1.8}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
      </svg>
    ),
  },
  {
    title: "Maintenance collections",
    body: "Record monthly fees, receipts, and outstanding dues without losing the payment trail.",
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth={1.8}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 14l2 2 4-4m5 2a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
  {
    title: "Treasury and reports",
    body: "Follow cash held by treasurers, expenses, and the monthly funds position.",
    icon: (
      <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth={1.8}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    ),
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-black text-xs font-bold text-white">
              AV
            </div>
            <div>
              <p className="text-sm font-bold uppercase tracking-tight">Anum Vista</p>
              <p className="text-xs font-medium text-slate-500">Apartment management</p>
            </div>
          </div>
          <Link
            href="/login"
            className="rounded-lg bg-black px-4 py-2 text-sm font-semibold text-white press-feedback"
          >
            Sign in
          </Link>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col px-6 py-12 sm:py-16">
        <div className="grid items-center gap-10 lg:grid-cols-2">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
              Anum Vista Welfare Association
            </p>
            <h1 className="mt-4 text-4xl font-bold tracking-tight text-slate-950 sm:text-5xl">
              The finance portal for Anum Vista apartments.
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-slate-600">
              Residents, maintenance fees, parking, and treasury — managed for the building in North Nazimabad.
            </p>
            <div className="mt-8">
              <Link
                href="/login"
                className="inline-flex rounded-lg bg-black px-5 py-2.5 text-sm font-semibold text-white press-feedback"
              >
                Sign in to the portal
              </Link>
            </div>
          </div>

          <figure className="overflow-hidden rounded-3xl border border-slate-200 bg-white">
            <svg
              viewBox="0 0 640 480"
              role="img"
              aria-label="Sketch of apartment blocks, a resident ledger, and maintenance records"
              className="aspect-[4/3] h-full w-full text-slate-900"
            >
              <rect width="640" height="480" fill="#f8fafc" />
              <g fill="#e2e8f0">
                {Array.from({ length: 12 }).map((_, row) =>
                  Array.from({ length: 16 }).map((_, col) => (
                    <circle key={`${row}-${col}`} cx={28 + col * 40} cy={24 + row * 40} r="1" />
                  )),
                )}
              </g>

              <g fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
                <path d="M78 392 V168 h46 V132 h38 V96 h52 V148 h34 V188 h40 V392" />
                <path d="M78 392 H288" />
                <path d="M124 168 V132 M162 132 V96 M214 96 V148 M248 148 V188" strokeOpacity="0.35" />

                <g strokeWidth="1.25">
                  {[0, 1, 2, 3].map((col) =>
                    [0, 1, 2, 3, 4].map((row) => (
                      <rect
                        key={`a-${col}-${row}`}
                        x={92 + col * 22}
                        y={186 + row * 34}
                        width="12"
                        height="16"
                        rx="1"
                      />
                    )),
                  )}
                  {[0, 1].map((col) =>
                    [0, 1, 2, 3, 4, 5].map((row) => (
                      <rect
                        key={`b-${col}-${row}`}
                        x={176 + col * 24}
                        y={164 + row * 32}
                        width="13"
                        height="15"
                        rx="1"
                      />
                    )),
                  )}
                  {[0, 1].map((col) =>
                    [0, 1, 2, 3].map((row) => (
                      <rect
                        key={`c-${col}-${row}`}
                        x={236 + col * 22}
                        y={206 + row * 38}
                        width="12"
                        height="16"
                        rx="1"
                      />
                    )),
                  )}
                </g>

                <path d="M108 392 v-18 h16 v18 M196 392 v-22 h18 v22 M252 392 v-16 h14 v16" />
              </g>

              <g transform="translate(318 86) rotate(-6)">
                <rect x="0" y="0" width="250" height="300" rx="16" fill="#ffffff" stroke="currentColor" strokeWidth="1.6" />
                <path d="M28 42 H150" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                <path d="M28 58 H108" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeOpacity="0.45" />
                {[0, 1, 2, 3, 4].map((row) => (
                  <g key={row} transform={`translate(0 ${96 + row * 36})`}>
                    <rect x="28" y="0" width="18" height="18" rx="4" fill="none" stroke="currentColor" strokeWidth="1.4" />
                    {row < 3 && (
                      <path d="M32 10 l4 4 l8-9" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                    )}
                    <path d="M60 9 H168" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" strokeOpacity="0.7" />
                    <path d="M188 9 H214" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" />
                  </g>
                ))}
              </g>

              <g transform="translate(468 292)">
                <circle cx="46" cy="46" r="44" fill="#0f172a" />
                <text x="46" y="54" textAnchor="middle" fill="#ffffff" fontSize="28" fontFamily="Arial, sans-serif" fontWeight="700">
                  ₨
                </text>
              </g>
            </svg>
          </figure>
        </div>

        <ul className="mt-14 grid gap-4 sm:grid-cols-3">
          {points.map((point) => (
            <li
              key={point.title}
              className="rounded-2xl border border-slate-200 bg-white p-5"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-100 text-slate-900">
                {point.icon}
              </div>
              <h2 className="mt-4 text-base font-semibold text-slate-950">{point.title}</h2>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{point.body}</p>
            </li>
          ))}
        </ul>
      </main>

      <footer className="bg-slate-950 text-slate-300">
        <div className="mx-auto grid max-w-6xl gap-10 px-6 py-12 sm:grid-cols-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">Association</p>
            <p className="mt-3 text-sm font-semibold leading-relaxed tracking-wide text-white">
              ANUM VISTA WELFARE ASSOCIATION
            </p>
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              Apartment management for the Anum Vista building in North Nazimabad.
            </p>
          </div>

          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">Address</p>
            <address className="mt-3 text-sm not-italic leading-relaxed text-slate-300">
              ROOM NO 1 , 3RD FLOOR PLOT NO D-2, ANUM VISTA, BLOCK -L NORTH NAZIMABAD,
              <br />
              Karachi Central North Nazimabad Town
            </address>
          </div>

          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">Phone</p>
            <p className="mt-3 text-sm text-slate-400">Pakistan</p>
            <a href="tel:+923223502909" className="mt-1 inline-block text-base font-semibold text-white hover:underline">
              +92 322 3502909
            </a>
            <p className="mt-1 text-sm text-slate-400">03223502909</p>
          </div>
        </div>
        <div className="border-t border-white/10">
          <div className="mx-auto flex max-w-6xl flex-col gap-3 px-6 py-4 text-sm sm:flex-row sm:items-center sm:justify-between">
            <p className="text-slate-500">Anum Vista Welfare Association</p>
            <div className="flex flex-col gap-2 sm:items-end">
              <Link href="/privacy" className="font-semibold text-white underline-offset-4 hover:underline">
                Privacy policy
              </Link>
              <Link href="/terms" className="font-semibold text-white underline-offset-4 hover:underline">
                Terms of service
              </Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
