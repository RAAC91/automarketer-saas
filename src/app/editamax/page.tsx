import type { Metadata } from "next";
import { Montserrat } from "next/font/google";

const display = Montserrat({ subsets: ["latin"], weight: ["700", "900"], variable: "--font-display" });

// Link do checkout (Kiwify, Hotmart, Eduzz, Mercado Pago…). Defina na Vercel:
// NEXT_PUBLIC_EDITAMAX_CHECKOUT_URL=https://pay.kiwify.com.br/xxxx
const CHECKOUT = process.env.NEXT_PUBLIC_EDITAMAX_CHECKOUT_URL || "#oferta";
const PRICE = "37,90";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000"),
  title: "EditaMax · o Claude edita seus Reels sozinho",
  description:
    "Grave, mande o vídeo e receba o Reels pronto: cortes, legendas animadas, motion graphics, zooms e efeitos sonoros. Skill para Claude Code por R$ 37,90.",
  openGraph: {
    title: "EditaMax · o Claude edita seus Reels sozinho",
    description: "Você grava. O Claude corta, legenda, anima e entrega o MP4 pronto para postar.",
    images: ["/editamax/poster.jpg"],
  },
};

const ACC = "#FF2D6F";

function Cta({ label = `Quero o EditaMax por R$ ${PRICE}`, className = "" }: { label?: string; className?: string }) {
  return (
    <a
      href={CHECKOUT}
      className={`inline-flex items-center justify-center gap-2 rounded-2xl px-7 py-4 text-base sm:text-lg font-black uppercase tracking-tight text-white transition-transform hover:scale-[1.02] active:scale-[0.99] shadow-[0_10px_40px_rgba(255,45,111,.45)] ${className}`}
      style={{ background: `linear-gradient(135deg, ${ACC}, #c2185b)`, fontFamily: "var(--font-display)" }}
    >
      {label}
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <path d="M5 12h14M13 5l7 7-7 7" />
      </svg>
    </a>
  );
}

function Check() {
  return (
    <span className="mt-0.5 flex h-6 w-6 flex-none items-center justify-center rounded-lg" style={{ background: ACC }}>
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
        <path d="M5 12.5l4.5 4.5L19 7.5" />
      </svg>
    </span>
  );
}

const H2 = ({ children }: { children: React.ReactNode }) => (
  <h2 className="text-3xl sm:text-4xl font-black uppercase leading-[1.05] tracking-tight" style={{ fontFamily: "var(--font-display)" }}>
    {children}
  </h2>
);
const Acc = ({ children }: { children: React.ReactNode }) => <span style={{ color: ACC }}>{children}</span>;

const features = [
  ["Corta os erros sozinho", "Repetições, gaguejadas, começos falsos (\"que você… quer\"), palavras que saíram erradas e pausas longas. Os cortes caem nas pausas da sua fala, sem estalo."],
  ["Legenda palavra por palavra", "No estilo que viraliza: cada palavra acende quando você fala e as palavras-chave ganham cor e zoom."],
  ["Motion graphics que explicam", "Gancho com palavra gigante, passos numerados, checklist ticando, tela de chat sendo digitada e CTA de comentário animado."],
  ["Zooms e ritmo", "Punch-ins nas frases fortes, flashes nos impactos e transições: o vídeo não fica parado nem um segundo."],
  ["Efeitos sonoros no lugar certo", "Whoosh, pop, clique, digitação e impacto sincronizados com cada animação."],
  ["Aumenta a resolução", "Gravou em baixa qualidade? Ele reconstrói o vídeo em 1080x1920 com IA antes de editar."],
  ["Feito para o Reels", "Textos dentro da área que o Instagram, o TikTok e o Shorts não cobrem com botões e legenda."],
  ["Você ajusta conversando", "\"Deixa a legenda maior\", \"usa o azul da minha marca\", \"troca o gancho\": ele refaz em minutos."],
];

const faq = [
  ["Preciso saber editar ou programar?", "Não. Você instala uma vez (copiar uma pasta), manda o vídeo e pede \"edita esse vídeo\". O Claude faz o resto e te entrega o MP4."],
  ["O que eu preciso ter?", "O Claude Code (app desktop do Claude, terminal ou claude.ai/code), que vem nos planos pagos do Claude (Pro ou superior), e um computador com 8 GB de RAM ou mais. As ferramentas de edição que o EditaMax usa são gratuitas e ele mesmo instala."],
  ["Funciona no chat normal do Claude?", "Não. O EditaMax precisa do Claude Code, porque instala e roda o editor de vídeo no seu computador. No chat comum do claude.ai ele não consegue renderizar o vídeo."],
  ["Quanto tempo leva para editar?", "Uns 5 a 10 minutos para um Reels de 30 segundos. Se o vídeo precisar de aumento de resolução, mais uns 20 a 30 minutos."],
  ["Que tipo de vídeo ele edita?", "Vídeo vertical de pessoa falando para a câmera, o formato clássico de Reels, TikTok e Shorts, de 15 a 90 segundos. Vídeo horizontal ele recorta para vertical."],
  ["Tem mensalidade?", `Não. É pagamento único de R$ ${PRICE} e o EditaMax é seu. Não há custo por vídeo editado.`],
  ["E a música?", "A música você coloca no próprio Instagram ou TikTok na hora de postar: usar um áudio em alta ajuda o alcance, e o vídeo já sai com voz e efeitos mixados."],
  ["E se eu não gostar?", "Você tem 7 dias de garantia: pede o reembolso e recebe 100% de volta, sem perguntas."],
];

export default function EditaMaxPage() {
  return (
    <div className={`${display.variable} relative min-h-screen w-full overflow-x-hidden bg-[#0b0710] text-white`}>
      {/* brilho de fundo */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-x-0 top-0 h-[900px]"
        style={{ background: `radial-gradient(700px 500px at 50% 0%, ${ACC}40, transparent 70%), radial-gradient(500px 400px at 90% 30%, #7a5cff30, transparent 70%)` }}
      />

      {/* topo */}
      <header className="relative mx-auto flex max-w-6xl items-center justify-between px-4 sm:px-6 py-5">
        <div className="flex items-center gap-2 text-lg font-black uppercase tracking-tight" style={{ fontFamily: "var(--font-display)" }}>
          <span className="flex h-8 w-8 items-center justify-center rounded-lg" style={{ background: ACC }}>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="#fff" aria-hidden><path d="M7 4l13 8-13 8z" /></svg>
          </span>
          EditaMax
        </div>
        <a href="#oferta" className="rounded-xl border border-white/15 px-4 py-2 text-sm font-semibold hover:bg-white/5">
          R$ {PRICE}
        </a>
      </header>

      {/* hero */}
      <section className="relative mx-auto grid max-w-6xl items-center gap-10 px-4 sm:px-6 pb-16 pt-6 lg:grid-cols-[1.1fr_.9fr] lg:pt-12">
        <div className="text-center lg:text-left">
          <p className="mb-4 inline-block rounded-full border border-white/15 bg-white/5 px-4 py-1.5 text-xs font-semibold uppercase tracking-widest text-white/80">
            Skill para Claude Code
          </p>
          <h1 className="text-[2.6rem] sm:text-6xl font-black uppercase leading-[0.98] tracking-tight" style={{ fontFamily: "var(--font-display)" }}>
            Você grava.
            <br />O Claude <Acc>edita sozinho.</Acc>
          </h1>
          <p className="mx-auto mt-6 max-w-xl text-lg text-white/75 lg:mx-0">
            Manda o vídeo e recebe o Reels pronto: sem gaguejadas e repetições, com legenda animada, motion graphics, zooms e efeitos sonoros.
            Sem abrir editor e sem ficar procurando template.
          </p>
          <div className="mt-8 flex flex-col items-center gap-3 lg:items-start">
            <Cta />
            <p className="text-sm text-white/55">Pagamento único · acesso imediato · garantia de 7 dias</p>
          </div>
        </div>

        {/* celular com o vídeo */}
        <div className="mx-auto w-[280px] sm:w-[320px]">
          <div className="relative rounded-[44px] border border-white/15 bg-black p-2.5 shadow-[0_40px_120px_rgba(255,45,111,.35)]">
            <video
              className="aspect-[9/16] w-full rounded-[36px] object-cover"
              src="/editamax/demo.mp4"
              poster="/editamax/poster.jpg"
              autoPlay
              muted
              loop
              playsInline
              controls
              preload="metadata"
            />
          </div>
          <p className="mt-3 text-center text-xs text-white/50">Editado 100% pelo EditaMax · toque para ouvir</p>
        </div>
      </section>

      {/* dor */}
      <section className="border-y border-white/10 bg-white/[0.02]">
        <div className="mx-auto max-w-4xl px-4 sm:px-6 py-16 text-center">
          <H2>
            Editar um Reels de 30 segundos <Acc>não devia levar 2 horas</Acc>
          </H2>
          <div className="mt-10 grid gap-4 text-left sm:grid-cols-3">
            {[
              ["Cortar cada erro", "Achar a gaguejada, a palavra repetida, a pausa sem graça… um por um, na timeline."],
              ["Legenda na mão", "Digitar, sincronizar, escolher fonte, animar palavra por palavra."],
              ["Caçar template e efeito", "Procurar animação, som de whoosh, transição, e torcer para combinar."],
            ].map(([t, d]) => (
              <div key={t} className="rounded-2xl border border-white/10 bg-[#120c17] p-5">
                <p className="font-bold">{t}</p>
                <p className="mt-2 text-sm text-white/65">{d}</p>
              </div>
            ))}
          </div>
          <p className="mt-8 text-lg text-white/80">
            O EditaMax faz tudo isso <strong className="text-white">sozinho</strong>, enquanto você grava o próximo.
          </p>
        </div>
      </section>

      {/* como funciona */}
      <section className="mx-auto max-w-6xl px-4 sm:px-6 py-20">
        <div className="text-center">
          <H2>
            Funciona em <Acc>3 passos</Acc>
          </H2>
        </div>
        <ol className="mt-12 grid gap-5 md:grid-cols-3">
          {[
            ["Instala uma vez", "Copia a pasta do EditaMax para o Claude. Na primeira vez ele instala as ferramentas de edição sozinho."],
            ["Manda o vídeo", "Abre o Claude Code e pede: \"edita esse vídeo com o EditaMax\". Só isso."],
            ["Recebe o MP4", "Em minutos você tem o Reels em 1080x1920, pronto para postar."],
          ].map(([t, d], i) => (
            <li key={t} className="relative rounded-3xl border border-white/10 bg-[#120c17] p-6">
              <span
                className="flex h-12 w-12 items-center justify-center rounded-full text-xl font-black"
                style={{ background: ACC, fontFamily: "var(--font-display)" }}
              >
                {i + 1}
              </span>
              <p className="mt-5 text-xl font-bold">{t}</p>
              <p className="mt-2 text-white/65">{d}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* antes e depois */}
      <section className="mx-auto max-w-4xl px-4 sm:px-6 pb-20">
        <div className="text-center">
          <H2>
            Antes e <Acc>depois</Acc>
          </H2>
          <p className="mt-3 text-white/60">O mesmo instante do vídeo: gravação original em 360p × resultado do EditaMax.</p>
        </div>
        <div className="mt-10 grid grid-cols-2 gap-3 sm:gap-6">
          {[
            ["/editamax/antes.jpg", "Antes", "Original 360x640, sem edição"],
            ["/editamax/depois.jpg", "Depois", "1080x1920, zoom, legenda e destaque"],
          ].map(([src, t, d]) => (
            <figure key={t} className="overflow-hidden rounded-3xl border border-white/10 bg-black">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={src} alt={`${t}: ${d}`} className="aspect-[9/16] w-full object-cover" loading="lazy" />
              <figcaption className="p-3 sm:p-4">
                <p className="font-black uppercase" style={{ fontFamily: "var(--font-display)", color: t === "Depois" ? ACC : undefined }}>
                  {t}
                </p>
                <p className="text-xs sm:text-sm text-white/60">{d}</p>
              </figcaption>
            </figure>
          ))}
        </div>
      </section>

      {/* o que faz */}
      <section className="border-y border-white/10 bg-white/[0.02]">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 py-20">
          <div className="text-center">
            <H2>
              Tudo o que um editor faria, <Acc>no automático</Acc>
            </H2>
          </div>
          <div className="mt-12 grid gap-4 sm:grid-cols-2">
            {features.map(([t, d]) => (
              <div key={t} className="flex gap-4 rounded-2xl border border-white/10 bg-[#120c17] p-5">
                <Check />
                <div>
                  <p className="font-bold">{t}</p>
                  <p className="mt-1 text-sm text-white/65">{d}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* para quem */}
      <section className="mx-auto max-w-4xl px-4 sm:px-6 py-20">
        <div className="text-center">
          <H2>
            Para quem <Acc>posta todo dia</Acc>
          </H2>
        </div>
        <ul className="mx-auto mt-10 grid max-w-2xl gap-3">
          {[
            "Criadores de conteúdo que gravam vários Reels por semana",
            "Experts e infoprodutores que vendem pelo Instagram",
            "Social medias que editam vídeos de clientes",
            "Negócios locais que querem aparecer sem contratar editor",
          ].map((t) => (
            <li key={t} className="flex gap-3 rounded-2xl border border-white/10 bg-[#120c17] p-4">
              <Check />
              <span>{t}</span>
            </li>
          ))}
        </ul>
      </section>

      {/* oferta */}
      <section id="oferta" className="relative px-4 sm:px-6 pb-20 scroll-mt-6">
        <div
          className="mx-auto max-w-lg rounded-[32px] border p-6 sm:p-10 text-center"
          style={{ borderColor: `${ACC}80`, background: "linear-gradient(180deg,#1a0f1f,#0f0a14)", boxShadow: `0 30px 100px ${ACC}30` }}
        >
          <p className="text-sm font-semibold uppercase tracking-widest text-white/60">EditaMax · Skill para Claude Code</p>
          <ul className="mt-6 space-y-3 text-left">
            {[
              "Skill EditaMax completa (edição automática de ponta a ponta)",
              "Cortes de erros, legendas, motion graphics, zooms e efeitos",
              "Aumento de resolução com IA",
              "Guia de instalação passo a passo",
              "Atualizações da versão 1 sem custo",
            ].map((t) => (
              <li key={t} className="flex gap-3">
                <Check />
                <span className="text-white/85">{t}</span>
              </li>
            ))}
          </ul>
          <div className="mt-8">
            <p className="text-white/50">Pagamento único de</p>
            <p className="mt-1 text-6xl font-black tracking-tight" style={{ fontFamily: "var(--font-display)" }}>
              <span className="align-top text-2xl">R$</span> {PRICE}
            </p>
            <p className="mt-1 text-sm text-white/50">no Pix ou no cartão</p>
          </div>
          <Cta label="Comprar agora" className="mt-8 w-full" />
          <div className="mt-6 flex items-center justify-center gap-3 rounded-2xl border border-white/10 bg-white/[0.03] p-4 text-left">
            <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke={ACC} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden className="flex-none">
              <path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z" />
              <path d="M8.5 12l2.5 2.5 4.5-5" />
            </svg>
            <p className="text-sm text-white/75">
              <strong className="text-white">Garantia de 7 dias.</strong> Não gostou? Pede o reembolso e recebe 100% de volta.
            </p>
          </div>
        </div>
      </section>

      {/* requisitos */}
      <section className="mx-auto max-w-3xl px-4 sm:px-6 pb-16">
        <div className="rounded-3xl border border-white/10 bg-[#120c17] p-6 sm:p-8">
          <p className="font-bold">Antes de comprar, confira se você tem:</p>
          <ul className="mt-4 space-y-2 text-white/75">
            <li>• <strong className="text-white">Claude Code</strong> (app desktop do Claude, terminal ou claude.ai/code), incluído nos planos pagos do Claude (Pro ou superior)</li>
            <li>• Computador Mac, Windows ou Linux com <strong className="text-white">8 GB de RAM</strong> ou mais</li>
            <li>• Vídeos <strong className="text-white">verticais de pessoa falando</strong>, de 15 a 90 segundos</li>
          </ul>
          <p className="mt-4 text-sm text-white/50">O EditaMax não funciona no chat comum do claude.ai, só no Claude Code.</p>
        </div>
      </section>

      {/* faq */}
      <section className="mx-auto max-w-3xl px-4 sm:px-6 pb-24">
        <div className="text-center">
          <H2>
            Perguntas <Acc>frequentes</Acc>
          </H2>
        </div>
        <div className="mt-10 space-y-3">
          {faq.map(([q, a]) => (
            <details key={q} className="group rounded-2xl border border-white/10 bg-[#120c17] p-5 open:border-white/20">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-bold">
                {q}
                <span className="text-2xl leading-none transition-transform group-open:rotate-45" style={{ color: ACC }}>
                  +
                </span>
              </summary>
              <p className="mt-3 text-white/70">{a}</p>
            </details>
          ))}
        </div>
        <div className="mt-12 flex justify-center">
          <Cta />
        </div>
      </section>

      <footer className="border-t border-white/10 px-4 sm:px-6 py-8 text-center text-xs text-white/40">
        <p>© {new Date().getFullYear()} EditaMax. Todos os direitos reservados.</p>
        <p className="mt-2">
          O EditaMax é um produto independente, não afiliado nem endossado pela Anthropic. Claude é marca registrada da Anthropic.
        </p>
      </footer>
    </div>
  );
}
