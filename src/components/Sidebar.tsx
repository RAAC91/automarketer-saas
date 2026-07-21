"use client";
import React from 'react';
import { HomeIcon, BotIcon, CalendarIcon, UsersIcon, BarChartIcon } from './Icons';
import Link from 'next/link';

export function Sidebar() {
  const menus = [
    { name: 'Dashboard', icon: HomeIcon, path: '/' },
    { name: 'Auto-Criador (IA)', icon: BotIcon, path: '#' },
    { name: 'Agendamentos', icon: CalendarIcon, path: '#' },
    { name: 'Concorrentes', icon: UsersIcon, path: '#' },
    { name: 'Analytics', icon: BarChartIcon, path: '#' },
  ];

  return (
    <aside className="w-64 border-r border-[#262626] bg-black flex flex-col p-4 hidden md:flex h-full fixed">
      <div className="text-xl font-bold mb-10 text-white flex items-center px-2 pt-2">
        <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-blue-600 to-blue-400 flex items-center justify-center mr-3 shadow-[0_0_15px_rgba(59,130,246,0.5)]">
          <span className="text-white text-sm">✦</span>
        </div>
        <span className="tracking-tight">AutoMarketer</span>
      </div>
      
      <nav className="flex flex-col gap-1 flex-grow">
        {menus.map((item, idx) => {
          const Icon = item.icon;
          const isActive = idx === 0; // Temporário
          return (
            <Link 
              key={item.name} 
              href={item.path}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                isActive 
                  ? 'bg-zinc-900 text-white shadow-sm border border-zinc-800' 
                  : 'text-zinc-400 hover:text-white hover:bg-zinc-900/50 border border-transparent'
              }`}
            >
              <Icon className="w-4 h-4" />
              {item.name}
            </Link>
          );
        })}
      </nav>
      
      <div className="mt-auto border-t border-[#262626] pt-4">
        <div className="flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-zinc-900/50 cursor-pointer transition-colors border border-transparent hover:border-zinc-800">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-zinc-700 to-zinc-900 border border-zinc-700"></div>
          <div className="flex flex-col">
            <span className="text-sm font-medium text-white">Agência Pro</span>
            <span className="text-xs text-zinc-500">Plano Elite</span>
          </div>
        </div>
      </div>
    </aside>
  );
}
