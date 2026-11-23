import { Header } from "@/components/Header";
import { KPICard } from "@/components/KPICard";
import { SparklesIcon, CalendarIcon } from "@/components/Icons";

export default function Home() {
  return (
    <div className="flex flex-col h-full w-full">
      <Header />
      
      <div className="p-8 w-full max-w-7xl mx-auto flex-1">
        <header className="mb-8 flex items-end justify-between">
          <div>
            <h1 className="text-2xl font-semibold mb-1 tracking-tight">Visão Geral da Máquina</h1>
            <p className="text-sm text-zinc-400">Suas métricas em tempo real e ações autônomas pendentes.</p>
          </div>
          <button className="bg-white text-black px-4 py-2 rounded-lg text-sm font-medium hover:bg-zinc-200 transition-colors flex items-center gap-2 shadow-[0_0_20px_rgba(255,255,255,0.1)]">
            <SparklesIcon className="w-4 h-4" />
            Nova Campanha (IA)
          </button>
        </header>

        {/* KPI Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <KPICard title="Seguidores Ativos" value="12,450" trend="12% 7d" trendUp={true} subtitle="vs semana passada" />
          <KPICard title="Engajamento Médio" value="8.4%" trend="2.1% 7d" trendUp={true} subtitle="Excelente" />
          <KPICard title="Posts Autônomos" value="14" trend="3 pendentes" trendUp={true} subtitle="Esta semana" />
          <KPICard title="Custo Equivalente" value="R$ 0,00" trend="Econômico" trendUp={true} subtitle="Gerado via IA Livre" />
        </div>

        {/* Main Content Areas */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Main Chart Placeholder */}
          <div className="lg:col-span-2 bg-[#0a0a0a] border border-[#262626] rounded-xl p-6 relative overflow-hidden flex flex-col">
            <div className="absolute top-0 left-0 w-full h-1 bg-gradient-to-r from-blue-600 via-purple-500 to-emerald-400 opacity-50"></div>
            <div className="flex justify-between items-center mb-6">
              <h3 className="text-sm font-medium text-white">Performance de Alcance</h3>
              <select className="bg-[#1a1a1a] border border-[#333] text-xs text-zinc-300 rounded px-2 py-1 outline-none">
                <option>Últimos 7 dias</option>
                <option>Últimos 30 dias</option>
              </select>
            </div>
            
            <div className="flex-1 flex flex-col items-center justify-center border border-dashed border-[#262626] rounded-lg bg-[#050505]">
              <div className="w-12 h-12 rounded-full bg-[#1a1a1a] flex items-center justify-center mb-3">
                <SparklesIcon className="w-5 h-5 text-zinc-500" />
              </div>
              <p className="text-sm text-zinc-400 font-medium">Gráfico de Performance em Tempo Real</p>
              <p className="text-xs text-zinc-600 mt-1">Conectado via Facebook Graph API</p>
            </div>
          </div>

          {/* Activity Feed */}
          <div className="bg-[#0a0a0a] border border-[#262626] rounded-xl p-6">
            <h3 className="text-sm font-medium text-white mb-4 flex items-center gap-2">
              <CalendarIcon className="w-4 h-4 text-blue-500" />
              Fila de Agendamento (Jitter)
            </h3>
            
            <div className="space-y-4">
              {[
                { time: 'Hoje, 18:30 (±15m)', title: 'Dica de Marketing (Carrossel)', status: 'Agendado' },
                { time: 'Amanhã, 09:15 (±20m)', title: 'Bom dia com Reels', status: 'Em Criação (IA)' },
                { time: 'Qua, 12:00 (±10m)', title: 'Análise de Concorrente', status: 'Rascunho' },
              ].map((item, idx) => (
                <div key={idx} className="flex flex-col pb-4 border-b border-[#1a1a1a] last:border-0 last:pb-0">
                  <span className="text-xs text-zinc-500 font-mono mb-1">{item.time}</span>
                  <span className="text-sm text-zinc-200 font-medium">{item.title}</span>
                  <div className="mt-2 flex items-center">
                    <span className={`text-[10px] px-2 py-0.5 rounded-full uppercase font-bold tracking-wide ${
                      item.status === 'Agendado' ? 'bg-blue-500/20 text-blue-400' :
                      item.status === 'Em Criação (IA)' ? 'bg-purple-500/20 text-purple-400 animate-pulse' :
                      'bg-zinc-800 text-zinc-400'
                    }`}>
                      {item.status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
            
            <button className="w-full mt-6 bg-[#1a1a1a] border border-[#333] text-xs text-zinc-300 py-2 rounded-lg hover:bg-[#262626] transition-colors font-medium">
              Ver Fila Completa
            </button>
          </div>
          
        </div>
      </div>
    </div>
  );
}
