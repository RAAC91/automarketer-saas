import React from 'react';

export function Header() {
  return (
    <header className="h-16 border-b border-[#262626] bg-black/50 backdrop-blur-md flex items-center px-8 sticky top-0 z-10 w-full">
      <div className="flex items-center text-sm font-medium text-zinc-400">
        <span className="hover:text-white cursor-pointer transition-colors">Agência Pro</span>
        <span className="mx-2 text-zinc-600">/</span>
        <span className="text-white">Dashboard</span>
      </div>
      
      <div className="ml-auto flex items-center gap-4">
        <button className="text-xs font-medium bg-[#1a1a1a] hover:bg-[#262626] border border-[#333] px-3 py-1.5 rounded-full transition-colors text-zinc-300 flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></div>
          Gemini AI Ativo
        </button>
      </div>
    </header>
  );
}
