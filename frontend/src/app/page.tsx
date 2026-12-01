import Link from "next/link";
import {
  ArrowDown,
  ArrowRight,
  Eye,
  FileKey2,
  Fingerprint,
  ScanSearch,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { GenerativeTree } from "@/components/ui/generative-tree";
const capabilities = [
  {
    icon: FileKey2,
    title: "Conceal with intent",
    description: "Place private text or supported files inside PNG carriers using a measured, reversible LSB workflow.",
  },
  {
    icon: ShieldCheck,
    title: "Encrypt payloads",
    description: "Protect embedded content with the backend’s AES-256-GCM support and a password you control.",
  },
  {
    icon: ScanSearch,
    title: "Inspect suspicious media",
    description: "Run available forensic tools and review their findings, limitations, and transparent risk assessment.",
  },
  {
    icon: Eye,
    title: "Recover hidden data",
    description: "Extract supported payloads and verify their integrity before viewing or downloading the result.",
  },
  {
    icon: Sparkles,
    title: "AI-assisted analysis",
    description: "Not available yet: this backend does not expose an AI analysis endpoint.",
  },
];

const process = [
  { index: "01", title: "Select a carrier", description: "Upload a PNG image and review its real payload capacity." },
  { index: "02", title: "Embed or inspect", description: "Choose an operation; encrypted embedding is optional." },
  { index: "03", title: "Review the evidence", description: "Download the output or inspect analysis findings and tool availability." },
];

export default function HomePage() {
  return (
    <div className="min-h-screen overflow-hidden bg-[#0A0A0A] text-[#F5F5F5]">
      <section className="relative flex min-h-[min(900px,100svh)] flex-col border-b border-[#262626]">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_50%_72%,rgba(197,139,58,0.12),transparent_42%)]" />
        <GenerativeTree windStrength={0.65} particleAmount={74} opacity={0.67} />
        <header className="relative z-10 mx-auto flex w-full max-w-[1440px] items-center justify-between px-5 py-5 sm:px-8 lg:px-14">
          <Link href="/" className="flex items-center gap-3" aria-label="StegoForensics home">
            <span className="flex h-9 w-9 items-center justify-center rounded border border-[#574328] bg-[#17130d] text-[#d6a45c]"><Fingerprint className="h-[18px] w-[18px]" /></span>
            <span>
              <span className="block text-[13px] font-semibold tracking-wide">StegoForensics</span>
              <span className="mt-1 block text-[9px] uppercase tracking-[0.2em] text-[#89847c]">Image intelligence</span>
            </span>
          </Link>
          <Link href="/dashboard" className="outline-button min-h-10 px-4 text-xs">Open workspace <ArrowRight className="h-3.5 w-3.5" /></Link>
        </header>

        <div className="relative z-[1] mx-auto flex w-full max-w-[1440px] flex-1 items-center px-5 pb-24 pt-16 sm:px-8 md:pb-32 lg:px-14">
          <div className="max-w-[1250px]">
            <p className="eyebrow mb-6 flex items-center gap-2"><span className="h-px w-8 bg-[#c58b3a]" />Steganography · Forensic analysis</p>
            <h1 className="max-w-[900px] text-[clamp(2.8rem,8vw,6.35rem)] font-medium leading-[0.99] tracking-[-0.065em] text-[#f5f5f5]">
              Secure Your Secrets.<br />
              <span className="text-[#d6a45c]">Understand Your Images.</span>
            </h1>
            <p className="mt-7 max-w-[550px] text-base leading-7 text-[#b3b0aa] sm:text-lg sm:leading-8">
              Embed encrypted payloads into images, recover hidden content, and inspect suspicious media with a transparent forensic toolkit.
            </p>
            <div className="mt-9 flex flex-wrap gap-3">
              <Link href="/dashboard" className="gold-button min-h-12 px-5 text-sm">Explore Platform <ArrowRight className="h-4 w-4" /></Link>
              <a href="#how-it-works" className="outline-button min-h-12 px-5 text-sm">How It Works</a>
            </div>
            <div className="mt-14 flex items-center gap-3 text-[10px] font-mono uppercase tracking-[0.13em] text-[#87827a]">
              <span className="h-px w-9 bg-[#66512f]" /> Local API · No operation history retained
            </div>
          </div>
        </div>
        <a href="#capabilities" aria-label="Scroll to platform capabilities" className="absolute bottom-7 left-1/2 z-10 flex -translate-x-1/2 flex-col items-center gap-2 text-[9px] uppercase tracking-[0.2em] text-[#89847c] transition-colors hover:text-[#d6a45c]">
          Scroll to explore <ArrowDown className="h-4 w-4" />
        </a>
      </section>

      <main>
        <section id="capabilities" className="mx-auto max-w-[1440px] px-5 py-20 sm:px-8 sm:py-28 lg:px-14">
          <div className="mb-10 flex flex-col gap-4 md:mb-14 md:flex-row md:items-end md:justify-between">
            <div>
              <p className="eyebrow">Platform capabilities</p>
              <h2 className="mt-4 max-w-xl text-3xl font-medium tracking-[-0.04em] sm:text-4xl">A considered toolkit for image intelligence.</h2>
            </div>
            <p className="max-w-sm text-sm leading-6 text-[#929299]">Built around working steganography endpoints and explicit forensic results—not simulated activity.</p>
          </div>
          <div className="grid border-l border-t border-[#292929] sm:grid-cols-2 lg:grid-cols-4">
            {capabilities.map(({ icon: Icon, title, description }, index) => (
              <article key={title} className="border-b border-r border-[#292929] p-6 sm:p-7 lg:p-8">
                <div className="flex items-center justify-between">
                  <Icon className="h-[19px] w-[19px] text-[#d6a45c]" strokeWidth={1.6} />
                  <span className="text-[10px] font-mono text-[#626268]">0{index + 1}</span>
                </div>
                <h3 className="mt-9 text-sm font-medium text-[#ececee]">{title}</h3>
                <p className="mt-2 text-xs leading-6 text-[#929299]">{description}</p>
              </article>
            ))}
          </div>
        </section>

        <section id="how-it-works" className="border-y border-[#252525] bg-[#101010]">
          <div className="mx-auto grid max-w-[1440px] gap-12 px-5 py-20 sm:px-8 sm:py-24 lg:grid-cols-[0.8fr_1.2fr] lg:gap-20 lg:px-14">
            <div>
              <p className="eyebrow">How it works</p>
              <h2 className="mt-4 max-w-md text-3xl font-medium leading-tight tracking-[-0.04em] sm:text-4xl">A focused workflow, from carrier to evidence.</h2>
              <p className="mt-5 max-w-md text-sm leading-6 text-[#929299]">Your browser sends files to the configured backend. Capacity and analysis results come from that service; when it is unavailable, the workspace says so.</p>
            </div>
            <div className="divide-y divide-[#292929] border-y border-[#292929]">
              {process.map((step) => (
                <div key={step.index} className="grid grid-cols-[48px_1fr] gap-4 py-5 sm:grid-cols-[64px_1fr] sm:gap-6">
                  <span className="pt-0.5 font-mono text-xs text-[#c58b3a]">{step.index}</span>
                  <div>
                    <h3 className="text-sm font-medium text-[#ededee]">{step.title}</h3>
                    <p className="mt-1.5 text-xs leading-5 text-[#929299]">{step.description}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto grid max-w-[1440px] gap-10 px-5 py-20 sm:px-8 sm:py-24 md:grid-cols-[0.8fr_1.2fr] lg:px-14">
          <div>
            <p className="eyebrow">Technology</p>
            <h2 className="mt-4 text-3xl font-medium tracking-[-0.04em]">Practical by design.</h2>
            <p className="mt-4 max-w-sm text-sm leading-6 text-[#929299]">The platform uses the technologies present in this project’s frontend and backend.</p>
          </div>
          <div className="grid grid-cols-2 content-start border-l border-t border-[#292929] sm:grid-cols-3">
            {[
              ["Web framework", "Next.js 16"],
              ["Frontend language", "TypeScript 5"],
              ["UI styling", "Tailwind CSS 4"],
              ["Backend", "FastAPI"],
              ["Image processing", "Pillow"],
              ["Payload integrity", "CRC32 · AES-GCM"],
            ].map(([label, value]) => (
              <div key={label} className="border-b border-r border-[#292929] p-4 sm:p-5">
                <p className="text-[10px] uppercase tracking-[0.1em] text-[#77777d]">{label}</p>
                <p className="mt-2 text-sm text-[#e2e2e4]">{value}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-[#262626]">
        <div className="mx-auto flex max-w-[1440px] flex-col gap-5 px-5 py-7 text-xs text-[#85858c] sm:flex-row sm:items-center sm:justify-between sm:px-8 lg:px-14">
          <Link href="/" className="font-medium tracking-wide text-[#d4d4d8]">StegoForensics</Link>
          <nav aria-label="Footer navigation" className="flex flex-wrap gap-x-5 gap-y-2">
            <Link href="/dashboard" className="hover:text-[#d6a45c]">Workspace</Link>
            <Link href="/hide-data" className="hover:text-[#d6a45c]">Embed</Link>
            <Link href="/analyze" className="hover:text-[#d6a45c]">Steganalysis</Link>
          </nav>
          <span>© 2026 StegoForensics</span>
        </div>
      </footer>
    </div>
  );
}
